from datetime import datetime
from decimal import ROUND_DOWN, Decimal

from app.errors import ApiError
from app.schemas import Material, MaterialOption, SourcingRequest, SourcingResult, Supplier
from app.services.catalog import age_status

UNITS = {
    "g": ("weight", Decimal("0.001")),
    "kg": ("weight", Decimal("1")),
    "cm2": ("area", Decimal("0.0001")),
    "m2": ("area", Decimal("1")),
}
CRC_PRECISION = Decimal("0.01")
QUANTITY_PRECISION = Decimal("0.0001")


def assess(
    lot: Material,
    supplier: Supplier,
    request: SourcingRequest,
    now: datetime,
    stale_days: int,
) -> MaterialOption:
    reasons = []
    severity = "eligible"
    quantity = unit_price = material_cost = landed_cost = None
    budget = "unknown"
    requested_dimension, requested_factor = UNITS[request.unit]
    verification = age_status(lot.verified_at, now, stale_days)

    if not lot.composition or not lot.source or not lot.role:
        reasons.append("documentation_missing")
    if lot.review_status != "eligible":
        reasons.append(f"review_{lot.review_status}")
    if lot.origin == "unknown":
        reasons.append("origin_unknown")
    if verification:
        reasons.append(verification)
    if lot.unit is None or lot.quantity is None:
        reasons.append("quantity_unknown")
    else:
        dimension, factor = UNITS[lot.unit]
        if dimension != requested_dimension:
            reasons.append("incompatible_unit")
        else:
            quantity = lot.quantity * factor / requested_factor
            if quantity < request.quantity:
                reasons.append("quantity_insufficient")
            if lot.unit_price_crc is not None:
                unit_price = lot.unit_price_crc * requested_factor / factor
                material_cost = (unit_price * request.quantity).quantize(CRC_PRECISION)
    if lot.role and lot.role != request.material_role:
        reasons.append("role_mismatch")

    excluded = {"role_mismatch", "incompatible_unit", "quantity_insufficient", "review_rejected"}
    if excluded.intersection(reasons):
        severity = "excluded"
    elif reasons:
        severity = "verify_first"
    extras = (lot.transport_crc, lot.handling_crc, lot.screening_crc)
    if material_cost is None or any(extra is None for extra in extras):
        reasons.append("landed_cost_unknown")
    else:
        landed_cost = (material_cost + sum(extras)).quantize(CRC_PRECISION)
        if request.budget_crc is not None:
            budget = "within" if landed_cost <= request.budget_crc else "over"

    return MaterialOption(
        lot=lot,
        supplier=supplier,
        quantity=quantity,
        unit=request.unit,
        unit_price_crc=unit_price,
        material_cost_crc=material_cost,
        estimated_cost_crc=landed_cost,
        status=severity,
        budget_status=budget,
        reasons=reasons,
    )


def compare(
    lots: list[Material],
    suppliers: list[Supplier],
    request: SourcingRequest,
    now: datetime,
    stale_days: int,
) -> SourcingResult:
    by_supplier = {supplier.id: supplier for supplier in suppliers}
    groups = {"eligible": [], "verify_first": [], "excluded": []}
    for lot in lots:
        if lot.supplier_id in by_supplier:
            option = assess(lot, by_supplier[lot.supplier_id], request, now, stale_days)
            groups[option.status].append(option)

    def rank(option: MaterialOption):
        return (
            option.budget_status == "over",
            option.estimated_cost_crc is None,
            option.estimated_cost_crc or Decimal(0),
            option.lot.origin != "pre_consumer_surplus",
            option.lot.id,
        )

    return SourcingResult(**{status: sorted(options, key=rank) for status, options in groups.items()})


def select_options(
    comparison: SourcingResult,
    ids: list[str],
    request: SourcingRequest,
    now: datetime,
    stale_days: int,
) -> tuple[list[MaterialOption], Decimal | None]:
    allowed = {option.lot.id: option for option in comparison.eligible}
    if any(id_ not in allowed for id_ in ids):
        raise ApiError("lot_unavailable", 422)
    share = (request.quantity / len(ids)).quantize(QUANTITY_PRECISION, rounding=ROUND_DOWN)
    if share <= 0:
        raise ApiError("invalid_input", 422)

    selected = []
    for index, id_ in enumerate(ids):
        option = allowed[id_]
        quantity = request.quantity - share * index if index == len(ids) - 1 else share
        selected.append(
            assess(
                option.lot,
                option.supplier,
                request.model_copy(update={"quantity": quantity}),
                now,
                stale_days,
            )
        )
    costs = [option.estimated_cost_crc for option in selected]
    return selected, sum(costs, Decimal(0)) if all(cost is not None for cost in costs) else None
