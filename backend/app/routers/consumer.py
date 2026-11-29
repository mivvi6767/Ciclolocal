from typing import Annotated
from uuid import UUID

import httpx
from fastapi import APIRouter, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.ai.assistant import assist
from app.ai.education import GuideRequest, GuideResponse, answer, select_topic
from app.ai.guide_discovery import search_preferences
from app.catalogue.grouping import group_recommendations
from app.catalogue.locations import approved_google_matches
from app.catalogue.models import PriceObservation, RetailListing
from app.catalogue.normalize import as_utc
from app.catalogue.query import ProductQuery, catalogue_listings, grouped_page, listing_rows
from app.dependencies import DB, Token, demo_only
from app.errors import ApiError, language
from app.models import utcnow
from app.routers.community import CommunityQuery, directory
from app.schemas import (
    BudgetInput,
    Catalog,
    CentralCountry,
    ChatRequest,
    ChatResult,
    ConsumerPlan,
    ConsumerPlanCreated,
    ConsumerPlanRequest,
    Contract,
    DemandReceipt,
    DemandRequest,
    LocalityID,
    LocalityReverse,
    LocalitySearch,
    OfferPriceObservation,
    Preferences,
    PublicLocality,
    RadiusKm,
    Recommendations,
    Region,
    SearchCoverage,
    SessionCreated,
    SessionRequest,
)
from app.services import demand, discovery, plans
from app.services.catalog import age_status, records
from app.services.google_places import (
    GoogleChoice,
    GoogleResolution,
    GoogleSearch,
    GoogleSuggestions,
    NearbyRequest,
    NearbyRetailer,
    places_for,
)
from app.services.matching import recommend, snapshot_stale
from app.services.openstreetmap import SubmittedLocality, submitted_locality
from app.services.search_evidence import classify

router = APIRouter()


@router.post("/demo/session", response_model=SessionCreated, status_code=201)
def demo_session(payload: SessionRequest, request: Request, db: DB):
    demo_only(request)
    return SessionCreated(role=payload.role, token=plans.start_session(db, payload.role))


@router.post("/sessions", response_model=SessionCreated, status_code=201)
def create_session(payload: SessionRequest, request: Request, db: DB):
    settings = request.app.state.settings
    scope = settings.consumer_catalogue_scope if payload.role == "consumer" else settings.catalogue_scope
    return SessionCreated(role=payload.role, token=plans.start_session(db, payload.role, scope),
                          dataset_scope=settings.catalogue_scope, is_sample=scope == "demo", is_prototype=scope == "preview")


def coverage_for(request, area):
    if area and area.radius_km and area.radius_km > request.app.state.settings.geo_max_radius_km:
        raise ApiError("invalid_input", 422)
    return discovery.resolve(area, request.app.state.location_provider,
                             sample=request.app.state.settings.catalogue_scope == "demo")


@router.get("/products", response_model=Catalog)
def products(request: Request, db: DB, query: Annotated[ProductQuery, Query()]):
    scope = request.app.state.settings.catalogue_scope
    sample = scope == "demo"
    settings = request.app.state.settings
    if query.radius_km is not None and query.radius_km > settings.geo_max_radius_km:
        raise ApiError("invalid_input", 422)
    coverage = coverage_for(request, query.access_area())
    sample_regions = None
    if sample and coverage and (coverage.country != "CR" or coverage.status != "country"):
        sample_regions = coverage.sample_regions
    estimate = discovery.estimate(
        BudgetInput(amount=query.budget_amount, currency=query.budget_currency)
        if sample and query.budget_amount is not None
        else None
    )
    listings, products_, cursor = grouped_page(
        catalogue_listings(
            db,
            utcnow(),
            request.app.state.settings.stale_days,
            query,
            default_radius=min(settings.geo_default_radius_km, settings.geo_max_radius_km),
            sample_regions=sample_regions,
            estimated_ceiling=estimate.amount_crc if estimate else None,
            scope=settings.consumer_catalogue_scope,
            coverage=coverage,
        ),
        query,
        scope=settings.consumer_catalogue_scope,
    )
    return Catalog(
        dataset_scope=scope,
        is_sample=sample,
        is_prototype=settings.consumer_catalogue_scope == "preview",
        regions=records(db, "region", Region) if sample else [],
        listings=listings,
        products=products_,
        next_cursor=cursor,
        coverage=coverage,
        budget_estimate=estimate,
        budget_conversion_unavailable=sample and query.budget_amount is not None and estimate is None,
        display_price=discovery.display_price(query.display_currency) if sample else None,
    )


@router.get("/listings/{listing_id}/price-history", response_model=list[OfferPriceObservation])
def price_history(listing_id: str, request: Request, db: DB, limit: Annotated[int, Query(ge=1, le=40)] = 20):
    scope = request.app.state.settings.consumer_catalogue_scope
    evidence = db.execute(listing_rows(ProductQuery(), scope=scope).where(RetailListing.id == listing_id)).first()
    if not evidence or scope not in evidence[4].allowed_uses:
        raise ApiError("not_found", 404)
    statement = select(PriceObservation).where(PriceObservation.dataset_scope == scope,
                                             PriceObservation.listing_id == listing_id)
    superseded = set(db.scalars(statement.with_only_columns(PriceObservation.supersedes_id)
        .where(PriceObservation.supersedes_id.is_not(None))))
    return [
        OfferPriceObservation(observed_at=as_utc(row.observed_at),
            amount=row.price_amount if row.price_amount is not None else row.price_crc,
            currency=row.currency, price_type=row.price_type, superseded=row.id in superseded)
        for row in db.scalars(statement.order_by(PriceObservation.observed_at.desc().nulls_last(),
                                                PriceObservation.ingestion_at.desc(), PriceObservation.id).limit(limit))
    ]


@router.post("/localities/search", response_model=list[PublicLocality])
def search_localities(payload: LocalitySearch, request: Request):
    return request.app.state.location_provider.autocomplete(payload.country, payload.query)


@router.post("/localities/submit", response_model=SubmittedLocality)
async def submit_locality(payload: LocalitySearch, request: Request, db: DB):
    return await submitted_locality(request, db, payload, language(request))


@router.post("/localities/reverse", response_model=PublicLocality | None)
def reverse_locality(payload: LocalityReverse, request: Request):
    return request.app.state.location_provider.reverse(payload.country, payload.latitude, payload.longitude)


@router.post("/localities/google", response_model=GoogleSuggestions)
async def google_search(payload: GoogleSearch, request: Request):
    places = places_for(request)
    if places is None:
        return GoogleSuggestions(status="disabled")
    try:
        return GoogleSuggestions(status="ready", suggestions=await places.autocomplete(payload, language(request)))
    except httpx.TimeoutException:
        return GoogleSuggestions(status="unavailable", reason="timeout")
    except httpx.NetworkError:
        return GoogleSuggestions(status="unavailable", reason="offline")
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        reason = "quota" if status == 429 else "credentials" if status in (401, 403) else None
        return GoogleSuggestions(status="unavailable", reason=reason)
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        return GoogleSuggestions(status="unavailable")


@router.post("/localities/google/resolve", response_model=GoogleResolution)
async def google_resolve(payload: GoogleChoice, request: Request):
    places = places_for(request)
    if places is None:
        return GoogleResolution()
    try:
        return GoogleResolution(locality=await places.resolve(payload, language(request)))
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        raise ApiError("unavailable", 503) from None


class NearbyArea(Contract):
    country: CentralCountry
    locality_id: LocalityID
    radius_km: RadiusKm


@router.post("/retailers/nearby", response_model=list[NearbyRetailer])
async def nearby_retailers(payload: NearbyArea, request: Request, db: DB):
    places = places_for(request)
    if places is None:
        raise ApiError("unavailable", 503)
    locality = discovery.gazetteer()[payload.country].get(payload.locality_id)
    if not locality or locality.latitude is None or locality.longitude is None or payload.radius_km > min(50, request.app.state.settings.geo_max_radius_km):
        raise ApiError("invalid_input", 422)
    try:
        retailers = await places.nearby(NearbyRequest(country=payload.country, latitude=locality.latitude,
            longitude=locality.longitude, radius_km=payload.radius_km), language(request))
        matches = approved_google_matches(db, payload.country, [store.id for store in retailers])
        return [store.model_copy(update={"retailer_location_id": matches.get(store.id)}) for store in retailers]
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        raise ApiError("unavailable", 503) from None


@router.post("/chat", response_model=ChatResult)
async def chat(payload: ChatRequest, request: Request):
    state = request.app.state
    return await assist(state.provider, state.settings, state.ai_limit, payload.message, language(request))


@router.post("/guide", response_model=GuideResponse)
async def guide(payload: GuideRequest, request: Request):
    state = request.app.state
    scope = state.settings.consumer_catalogue_scope
    search_status, preferences = search_preferences(payload)
    recommendations, programs = None, []
    if preferences and state.session_factory:
        def grounded():
            with state.session_factory() as db:
                area = preferences.access_area
                coverage = coverage_for(request, area)
                recommendations = match(db, preferences, request, coverage)
                query = CommunityQuery(country=area.country, locality_id=area.locality_id, radius_km=area.radius_km,
                                       access_type="donated" if preferences.free_only else None, limit=8)
                return recommendations, directory(request, db, query).programs
        try:
            recommendations, programs = await run_in_threadpool(grounded)
        except (SQLAlchemyError, ApiError):
            search_status = "unavailable"
    elif preferences:
        search_status = "unavailable"
    result = await answer(
        payload, language(request), state.provider if search_status != "unavailable" else None,
        state.ai_limit, state.settings.ai_timeout_seconds, recommendations,
    )
    result.search_status = search_status
    result.recommendations, result.community_programs = recommendations, programs
    if result.search_status == "not_requested" and scope == "preview" and state.session_factory and payload.country and select_topic(payload)[2] != "health":
        def examples():
            with state.session_factory() as db:
                rows = catalogue_listings(
                    db, utcnow(), state.settings.stale_days,
                    ProductQuery(country=payload.country, category=result.product_context), scope=scope,
                )
                products = {}
                for item in sorted(rows, key=lambda item: item.id):
                    products.setdefault(item.canonical_product_id or item.product_id, item)
                return list(products.values())[:3]
        try:
            result.catalogue_examples = await run_in_threadpool(examples)
        except SQLAlchemyError:
            pass
    return result


def match(
    db: DB, preferences: Preferences, request: Request, coverage: SearchCoverage | None
) -> Recommendations:
    now = utcnow()
    scope = request.app.state.settings.catalogue_scope
    sample = scope == "demo"
    stale_days = request.app.state.settings.stale_days
    listings = catalogue_listings(
        db, now, stale_days, ProductQuery(country=coverage.country) if coverage else None,
        sample_regions=coverage.sample_regions if sample and coverage else None,
        scope=request.app.state.settings.consumer_catalogue_scope, coverage=coverage,
    ) if sample or coverage else []
    result = recommend(
        listings,
        preferences,
        now,
        stale_days,
        coverage,
        discovery.estimate(preferences.budget_input) if sample else None,
        discovery.display_price(preferences.display_currency) if sample else None,
        scope=scope,
    )
    result.is_prototype = request.app.state.settings.consumer_catalogue_scope == "preview"
    result.discovery_outcome = classify(result)
    result.products = group_recommendations(result)
    return result


@router.post("/recommendations", response_model=Recommendations)
async def recommendations(payload: Preferences, request: Request, db: DB):
    area = payload.access_area
    coverage = coverage_for(request, area)
    if area and not area.locality_id and area.query and request.app.state.osm_places is not None:
        resolved = await submitted_locality(
            request, db, LocalitySearch(country=area.country, query=area.query), language(request),
        )
        if resolved.provider == "osm" and resolved.locality:
            area = area.model_copy(update={"locality_id": resolved.locality.id, "query": None})
            payload = payload.model_copy(update={"access_area": area})
            coverage = coverage_for(request, area)
            coverage.location_provider = "osm"
    return await run_in_threadpool(match, db, payload, request, coverage)


@router.post("/plans", response_model=ConsumerPlanCreated, status_code=201)
def create_plan(payload: ConsumerPlanRequest, request: Request, db: DB, token: Token):
    scope = request.app.state.settings.catalogue_scope
    actor = plans.require_role(db, token, "consumer", request.app.state.settings.consumer_catalogue_scope)
    coverage = coverage_for(request, payload.preferences.access_area)
    if scope == "live" and not coverage:
        raise ApiError("invalid_input", 422)
    preferences = payload.preferences
    if coverage:
        if coverage.status in ("unverified", "ambiguous"):
            raise ApiError("invalid_input", 422)
        preferences = preferences.model_copy(update={"access_area": discovery.stored_area(coverage)})
        payload = payload.model_copy(update={"preferences": preferences})

    def snapshot():
        return {
            "is_sample": scope == "demo",
            "is_prototype": request.app.state.settings.consumer_catalogue_scope == "preview",
            "dataset_scope": scope,
            "preferences": preferences.model_dump(mode="json"),
            "result": match(db, preferences, request, coverage).model_dump(mode="json"),
        }

    row, key = plans.save_plan(db, actor, token, "consumer", payload.client_request_id, payload, snapshot)
    return {**plans.plan_data(row), "token": key}


@router.get("/plans/{plan_id}", response_model=ConsumerPlan)
def get_plan(plan_id: UUID, request: Request, db: DB, token: Token):
    row = plans.authorized_plan(db, plan_id, token, "consumer", request.app.state.settings.consumer_catalogue_scope)
    receipt = demand.receipt_for_plan(db, row)
    data = plans.plan_data(row)
    now = utcnow()
    stale_days = request.app.state.settings.stale_days
    stale = age_status(data["created_at"], now, stale_days) == "outdated" or snapshot_stale(
        Recommendations.model_validate(data["result"]),
        now,
        stale_days,
    )
    result = Recommendations.model_validate(data["result"])
    if not result.products:
        result.products = group_recommendations(result)
    return {**data, "result": result, "demand_id": receipt, "snapshot_stale": stale}


@router.post("/demand", response_model=DemandReceipt, status_code=201)
def contribute(payload: DemandRequest, request: Request, db: DB, token: Token):
    demo_only(request)
    row = plans.authorized_plan(db, payload.plan_id, token, "consumer")
    return DemandReceipt(id=demand.contribute(db, row, utcnow()))


@router.delete("/demand/{signal_id}", status_code=204, response_class=Response)
def withdraw(signal_id: UUID, request: Request, db: DB, token: Token):
    demo_only(request)
    demand.withdraw(db, str(signal_id), token)
    return Response(status_code=204)
