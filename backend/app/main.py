from contextlib import asynccontextmanager
from uuid import uuid4

import httpx
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from starlette.datastructures import Headers

from app.ai.assistant import RateLimit
from app.ai.openai_compatible import OpenAICompatible
from app.ai.provider import AIProvider
from app.catalogue.models import (
    CommunityProgram,
    DistributionLocation,
    OSMGeocodingCache,
    PartnershipInquiry,
    PriceObservation,
    PrototypePage,
    RetailerLocation,
    Source,
)
from app.catalogue.query import ProductQuery, listing_rows
from app.config import Settings
from app.database import make_engine, session_factory
from app.dependencies import DB, demo_only
from app.errors import ApiError, language, response
from app.models import CatalogRecord, SavedPlan
from app.routers import business, community, consumer, locations, market
from app.services.discovery import LocalLocationProvider
from app.services.google_places import GooglePlaces
from app.services.openstreetmap import NominatimProvider
from app.services.openstreetmap import configured as osm_configured


class RequestLimits:
    def __init__(self, app, maximum: int = 16_384):
        self.app = app
        self.maximum = maximum

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope["path"]
        if path.startswith("/api/v1/"):
            original_send = send
            correlation = str(uuid4()).encode("ascii")

            async def no_store(event):
                if event["type"] == "http.response.start":
                    event["headers"] = [*event.get("headers", []), (b"cache-control", b"no-store"),
                                        (b"x-request-id", correlation)]
                await original_send(event)

            send = no_store

        if scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            body.extend(event.get("body", b""))
            if len(body) > self.maximum:
                headers = Headers(scope=scope)
                locale = "en" if headers.get("accept-language", "").lower().startswith("en") else "es"
                await response("too_large", 413, locale)(scope, receive, send)
                return
            if not event.get("more_body"):
                break
        replayed = False

        async def replay():
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)


def create_app(settings: Settings | None = None, provider: AIProvider | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        engine = make_engine(settings.db_url) if settings.db_url else None
        application.state.session_factory = session_factory(engine) if engine else None
        active_provider = provider or (OpenAICompatible(settings) if settings.ai_configured else None)
        application.state.provider = active_provider
        key = settings.google_places_api_key.get_secret_value()
        places_http = httpx.AsyncClient(timeout=5, trust_env=False) if settings.google_places_enabled and key and settings.catalogue_scope == "live" else None
        application.state.places = GooglePlaces(key, places_http) if places_http else None
        osm_http = httpx.AsyncClient(timeout=6, headers={"User-Agent": settings.osm_user_agent}) if osm_configured(settings) else None
        application.state.osm_places = NominatimProvider(settings.osm_nominatim_url, osm_http) if osm_http else None
        try:
            yield
        finally:
            if places_http:
                await places_http.aclose()
            if osm_http:
                await osm_http.aclose()
            if active_provider:
                await active_provider.close()
            if engine:
                engine.dispose()

    application = FastAPI(title="CicloLocal API", version="1.12.0", lifespan=lifespan)
    application.state.settings = settings
    application.state.location_provider = LocalLocationProvider()
    application.state.ai_limit = RateLimit()
    application.state.market_question_limit = RateLimit(120)
    application.state.market_query_limit = RateLimit(240)
    application.state.partnership_limit = RateLimit(10)
    application.state.places_limit = RateLimit(90)
    application.add_middleware(RequestLimits)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Accept-Language"],
        expose_headers=["X-Request-ID"],
    )

    @application.exception_handler(ApiError)
    async def api_error(request: Request, error: ApiError):
        return response(error.code, error.status, language(request))

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _error: RequestValidationError):
        return response("invalid_input", 422, language(request))

    @application.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, _error: SQLAlchemyError):
        return response("unavailable", 503, language(request))

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/ready")
    def ready(db: DB) -> dict[str, str]:
        db.execute(select(SavedPlan.dataset_scope).limit(1))
        db.execute(select(RetailerLocation.id).limit(1))
        db.execute(select(DistributionLocation.id).limit(1))
        if settings.catalogue_scope == "live":
            db.execute(select(Source.geography_snapshot_at).limit(1))
            db.execute(select(RetailerLocation.osm_type).limit(1))
            if osm_configured(settings):
                db.execute(select(OSMGeocodingCache.id).limit(1))
            db.execute(select(PriceObservation.price_amount).limit(1))
            db.execute(select(CommunityProgram.id).limit(1))
            db.execute(select(PartnershipInquiry.id).limit(1))
            if settings.consumer_catalogue_scope == "preview":
                db.execute(select(PrototypePage.id).limit(1))
            return {"status": "ready"}
        if not db.scalar(select(CatalogRecord.id).where(CatalogRecord.kind == "region").limit(1)):
            raise ApiError("unavailable", 503)
        if not any("demo" in row[4].allowed_uses for row in db.execute(listing_rows(ProductQuery()))):
            raise ApiError("unavailable", 503)
        return {"status": "ready"}

    for router in (consumer.router, market.router, community.router, locations.router):
        application.include_router(router, prefix="/api/v1")
    application.include_router(business.router, prefix="/api/v1", dependencies=[Depends(demo_only)])
    return application


app = create_app()
