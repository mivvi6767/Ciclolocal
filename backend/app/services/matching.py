from datetime import datetime
from decimal import Decimal

from app.catalogue.pricing import payable, payable_original
from app.schemas import (
    BudgetEstimate,
    DisplayPrice,
    Listing,
    Preferences,
    ProductOption,
    Recommendations,
    SearchCoverage,
)
from app.services.catalog import age_status

CATEGORIES = {"disposable": "disposable_pad", "reusable": "reusable_pad"}


def assess(
    listing: Listing,
    preferences: Preferences,
    now: datetime,
    stale_days: int,
    budget: Decimal | int | None,
) -> ProductOption:
    reasons = []
    quantity = preferences.quantity
    packs = 1 if preferences.cost_basis or preferences.free_only else None
    if quantity is not None and listing.pack_quantity is not None:
        packs = (quantity + listing.pack_quantity - 1) // listing.pack_quantity
    delivery_requested = preferences.pickup == "delivery_only"
    subtotal, total = payable(listing, packs, delivery_requested)
    original_subtotal, original_total = payable_original(listing, packs, delivery_requested)
    verification = age_status(listing.availability_observed_at, now, stale_days)
    status = "available"
    if not listing.is_sample and listing.coverage_scope not in ("branch", "locality"):
        status = "unknown"
    elif verification == "outdated":
        status = "outdated"
    elif verification or listing.availability == "unknown":
        status = "unknown"
    elif listing.availability == "out_of_stock":
        status = "insufficient"
    elif listing.stock_units is None or packs is None or listing.pack_quantity is None:
        status = "unknown"
    elif listing.stock_units < packs * listing.pack_quantity:
        status = "insufficient"
    if verification:
        reasons.append(verification)
    if status != "available":
        reasons.append(f"stock_{status}")
    if (listing.price_crc if listing.is_sample else listing.price_amount) is None:
        reasons.append("price_unknown")
    elif listing.price_status != "current":
        reasons.append(f"price_{listing.price_status or 'unverified'}")
    if (subtotal is not None and total is None) or (original_subtotal is not None and original_total is None):
        reasons.append("cost_incomplete")
    if listing.pack_quantity is None or (quantity is None and packs is None):
        reasons.append("quantity_unknown")
    if budget is None and (listing.is_sample or preferences.budget_input is not None or preferences.budget_crc is not None):
        reasons.append("budget_unknown")
    if listing.reusable:
        reasons.append(
            {
                "yes": "care_available",
                "no": "care_unavailable",
                "unknown": "care_unknown",
            }[preferences.care_access]
        )
    if delivery_requested and listing.delivery is not True:
        reasons.append("delivery_unknown")
    if not delivery_requested and listing.pickup_available is not True:
        reasons.append("pickup_unknown")
    if (listing.region_id if listing.is_sample else listing.locality_id) is None:
        reasons.append("location_unknown")
    if listing.access_conditions:
        reasons.append("access_conditions")
    if preferences.absorbency and listing.absorbency is None:
        reasons.append("absorbency_unknown")
    if preferences.size and listing.size is None:
        reasons.append("size_unknown")
    return ProductOption(
        listing=listing,
        is_sample=listing.is_sample,
        dataset_scope=listing.dataset_scope,
        pack_subtotal_amount=original_subtotal,
        total_amount=original_total,
        packs_required=packs,
        total_crc=total,
        pack_subtotal_crc=subtotal,
        stock_status=status,
        reasons=reasons,
    )


def recommend(
    listings: list[Listing],
    preferences: Preferences,
    now: datetime,
    stale_days: int,
    coverage: SearchCoverage | None = None,
    budget_estimate: BudgetEstimate | None = None,
    display_price: DisplayPrice | None = None,
    *,
    scope: str = "demo",
) -> Recommendations:
    confirmed, over_budget, verify_first, community = [], [], [], []
    categories = set()
    category = preferences.category or CATEGORIES.get(preferences.product_preference)
    selected = set(preferences.categories or ([category] if category else []))
    requested_reuse = {"disposable": False, "reusable": True}.get(
        preferences.reusability or preferences.product_preference
    )
    budget = budget_estimate.amount_crc if budget_estimate else preferences.budget_crc
    if preferences.free_only:
        budget = 0
    anchor = coverage.anchor_region if coverage else preferences.region_id
    live = scope == "live"
    comparable = False
    for listing in listings:
        if not live and coverage and listing.region_id not in coverage.sample_regions:
            continue
        if not live and not coverage and preferences.pickup != "nearby" and listing.region_id not in (None, anchor):
            continue
        if preferences.pickup == "delivery_only" and listing.delivery is False:
            continue
        if not live and listing.reusable and preferences.care_access == "no":
            continue
        if preferences.absorbency and listing.absorbency not in (None, preferences.absorbency):
            continue
        if preferences.size and listing.size not in (None, preferences.size):
            continue
        effective_budget = budget
        if live and not preferences.free_only:
            input_currency = preferences.budget_input.currency if preferences.budget_input else "CRC"
            effective_budget = None
            if input_currency == listing.currency:
                effective_budget = preferences.budget_input.amount if preferences.budget_input else preferences.budget_crc
                comparable = comparable or effective_budget is not None
        option = assess(listing, preferences, now, stale_days, effective_budget)
        total = option.total_amount if live else option.total_crc
        if preferences.free_only and (
            total != 0 or (live and listing.access_type == "retail")
            or listing.price_status not in ("current", "conditional")
        ):
            continue
        if listing.access_type != "retail":
            community.append(option)
        if (selected and listing.category not in selected) or (
            requested_reuse is not None and listing.reusable is not requested_reuse
        ):
            if (
                option.stock_status == "available"
                and total is not None
                and listing.price_status == "current"
            ):
                categories.add(listing.category)
            continue

        if option.stock_status == "insufficient":
            verify_first.append(option)
            continue
        if total is not None and effective_budget is not None and total > effective_budget and (
            not live or listing.price_status == "current"
        ):
            option.reasons.append("over_budget")
            over_budget.append(option)
        elif option.stock_status == "available" and len(set(option.reasons) - {"care_available"}) == 0:
            if effective_budget is not None:
                option.reasons.append("budget_fit")
            confirmed.append(option)
        else:
            verify_first.append(option)

    def rank(option: ProductOption):
        if live:
            locality = coverage.locality.id if coverage and coverage.locality else None
            return (option.listing.distance_km is None, option.listing.distance_km or 0,
                    option.listing.locality_id != locality, option.total_amount is None,
                    option.listing.currency or "", option.total_amount or 0, option.listing.id)
        return (
            option.listing.region_id != anchor,
            option.total_crc is None,
            option.total_crc if option.total_crc is not None else 0,
            option.listing.id,
        )

    outcome = "uncertain" if live and not (confirmed or over_budget or verify_first) else "unmatched"
    if confirmed:
        outcome = "matched"
    elif any(option.stock_status != "insufficient" for option in verify_first) or (
        coverage and coverage.status != "resolved"
    ):
        outcome = "uncertain"

    shown = {option.listing.id for option in confirmed + over_budget + verify_first}
    return Recommendations(
        is_sample=not live,
        dataset_scope=scope,
        matches=sorted(confirmed, key=rank),
        over_budget=sorted(over_budget, key=rank),
        verify_first=sorted(verify_first, key=rank),
        community=sorted((item for item in community if item.listing.id not in shown), key=rank),
        alternatives=sorted(categories),
        outcome=outcome,
        coverage=coverage,
        budget_estimate=budget_estimate,
        budget_conversion_unavailable=preferences.budget_input is not None and (
            (bool(listings) and not comparable and not preferences.free_only) if live else budget_estimate is None
        ),
        display_price=display_price,
        free_only=bool(preferences.free_only),
        cost_basis=preferences.cost_basis,
    )


def snapshot_stale(result: Recommendations, now: datetime, stale_days: int) -> bool:
    for option in result.matches:
        listing = option.listing
        for observed in (
            listing.price_observed_at or listing.verified_at,
            listing.availability_observed_at or listing.verified_at,
        ):
            if age_status(observed, now, stale_days) == "outdated":
                return True
        if listing.promotion_expires_at and listing.promotion_expires_at <= now:
            return True
    return False
