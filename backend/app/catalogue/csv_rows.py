import csv
import io
import re
from datetime import datetime
from decimal import Decimal
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, ValidationError

from app.catalogue.normalize import CATEGORY_DETAILS, gtin14, parse_instant, parse_price
from app.geography import BranchEvidence
from app.schemas import (
    Absorbency,
    AccessType,
    Availability,
    BudgetCurrency,
    Category,
    CentralCountry,
    LocalityID,
    Money,
    PriceType,
    RegionID,
    Size,
    UnitKind,
)

Scope = Literal["demo", "research", "live", "preview"]
REGIONS = set(RegionID.__args__)
MAX_BYTES = 2_000_000
MAX_ROWS = 2000
MAX_FIELD = 1000
REQUIRED = set(
    "source_id,external_id,product_name_es,brand,category,variant_label,pack_quantity,unit_kind,retailer,"
    "region_id,price_crc,currency,price_type,availability,observed_at,availability_observed_at,"
    "source_url,access_type,dataset_scope".split(",")
)
OPTIONAL = set(
    "product_name_en,manufacturer,reusable,absorbency,wings,size,description_ref,gtin,retailer_website,channel,"
    "store_reference,pickup_notes,pickup,delivery,stock_units,access_conditions,conditions,"
    "promotion_expires_at,tax_included,shipping_included,mandatory_fee_crc,delivery_fee_crc,"
    "external_observation_id,row_identity,supersedes_id,country_code,locality_id,coverage_scope,"
    "price_amount,mandatory_fee_amount,delivery_fee_amount,branch_location,branch_external_id".split(",")
)


class CsvRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: str
    dataset_scope: Scope
    external_id: str
    product_name_es: str
    product_name_en: str | None = None
    brand: str | None
    manufacturer: str | None = None
    category: Category
    reusable: bool | None = None
    absorbency: Absorbency | None = None
    wings: bool | None = None
    size: Size | None = None
    description_ref: str | None = None
    variant_label: str | None
    pack_quantity: int | None
    unit_kind: UnitKind
    gtin: str | None = None
    retailer: str
    retailer_website: str | None = None
    channel: Literal["retail", "ngo", "institution", "online"] | None = None
    store_reference: str | None = None
    branch_location: BranchEvidence | None = None
    branch_external_id: str | None = None
    region_id: str | None
    price_crc: int | None
    currency: BudgetCurrency
    country_code: CentralCountry = "CR"
    locality_id: LocalityID | None = None
    coverage_scope: Literal["branch", "locality", "chain", "online", "unknown"] | None = None
    price_amount: Money | None = None
    mandatory_fee_amount: Money | None = None
    delivery_fee_amount: Money | None = None
    price_type: PriceType
    availability: Availability
    stock_units: int | None = None
    observed_at: datetime | None
    availability_observed_at: datetime | None
    source_url: str | None
    access_type: AccessType
    pickup_notes: str | None = None
    pickup: bool | None = None
    delivery: bool | None = None
    access_conditions: str | None = None
    conditions: str | None = None
    promotion_expires_at: datetime | None = None
    tax_included: bool | None = None
    shipping_included: bool | None = None
    mandatory_fee_crc: int | None = None
    delivery_fee_crc: int | None = None
    external_observation_id: str | None = None
    row_identity: str | None = None
    supersedes_id: str | None = None


def integer(value: str, minimum: int, maximum: int) -> int | None:
    if not value:
        return None
    if not re.fullmatch(r"[0-9]{1,9}", value) or not minimum <= int(value) <= maximum:
        raise ValueError(f"Enter an integer from {minimum} to {maximum}")
    return int(value)


def boolean(value: str) -> bool | None:
    if value.casefold() not in ("", "true", "false"):
        raise ValueError("Enter true, false or an empty field")
    return {"true": True, "false": False, "": None}[value.casefold()]


def verify_url(value: str | None, scope: Scope) -> None:
    if not value:
        return
    try:
        url = urlsplit(value)
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError()
        if scope == "demo" and not url.hostname.endswith((".test", ".example", ".invalid")):
            raise ValueError()
    except ValueError:
        raise ValueError("Use an HTTPS URL, with a reserved fictional domain for a demo URL") from None


def decode_row(raw: dict, source: str, scope: Scope, price_locale: str | None) -> CsvRow:
    text = {k: v.strip() for k, v in raw.items()}
    if text["source_id"] != source or text["dataset_scope"] != scope:
        raise ValueError("CSV source and scope must match operator arguments")
    for field in ("product_name_es", "external_id", "retailer"):
        if not text[field]:
            raise ValueError(f"{field} is required")
    long_fields = {
        "description_ref",
        "retailer_website",
        "source_url",
        "pickup_notes",
        "access_conditions",
        "conditions",
        "branch_location",
    }
    for field, value in text.items():
        if len(value) > (5000 if field == "branch_location" else MAX_FIELD if field in long_fields else 200):
            raise ValueError(f"{field} exceeds its length limit")
    values = {k: v or None for k, v in text.items()}
    values["country_code"] = text.get("country_code") or "CR"
    values["price_type"] = text["price_type"] or "unknown"
    values["availability"] = text["availability"] or "unknown"
    converters = {
        "pack_quantity": lambda x: integer(x, 1, 1000),
        "stock_units": lambda x: integer(x, 0, 100_000_000),
        "gtin": gtin14,
        **{
            field: parse_instant
            for field in ("observed_at", "availability_observed_at", "promotion_expires_at")
        },
        **{
            field: lambda x: parse_price(x, price_locale)
            for field in (
                "price_crc",
                "mandatory_fee_crc",
                "delivery_fee_crc",
            )
        },
        **{
            field: boolean
            for field in (
                "reusable",
                "wings",
                "pickup",
                "delivery",
                "tax_included",
                "shipping_included",
            )
        },
    }
    for field, convert in converters.items():
        try:
            values[field] = convert(text.get(field, ""))
        except ValueError as exc:
            raise ValueError(f"{field}: {exc}") from None
    for field in ("price_amount", "mandatory_fee_amount", "delivery_fee_amount"):
        value = text.get(field, "")
        if value and not re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,4})?", value):
            raise ValueError(f"{field} requires a dot-decimal amount")
        values[field] = Decimal(value) if value else None
    try:
        if text.get("branch_location"):
            values["branch_location"] = BranchEvidence.model_validate_json(text["branch_location"])
        row = CsvRow.model_validate(values)
    except ValidationError as exc:
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors(include_input=False))
        raise ValueError(f"Invalid field values: {fields}") from None

    if row.branch_location or row.branch_external_id:
        if scope != "live" or row.coverage_scope != "branch":
            raise ValueError("Location evidence requires an explicitly branch-scoped live offer")
        branch = row.branch_location
        if branch:
            if branch.country_code != row.country_code or (
                row.locality_id and branch.locality_id and row.locality_id != branch.locality_id
            ) or (row.branch_external_id and row.branch_external_id != branch.external_location_id):
                raise ValueError("Branch evidence disagrees with the listing")
            row.branch_external_id = branch.external_location_id
    monetary_fields = (
        ("price_crc", "price_amount"),
        ("mandatory_fee_crc", "mandatory_fee_amount"),
        ("delivery_fee_crc", "delivery_fee_amount"),
    )
    if scope in ("live", "preview"):
        from app.services.discovery import gazetteer

        if not row.source_url or not text.get("country_code") or row.region_id:
            raise ValueError("Live rows require a country and source URL and cannot use demo regions")
        if row.locality_id and row.locality_id not in gazetteer()[row.country_code]:
            raise ValueError("Locality must belong to the source country")
        if row.coverage_scope in ("branch", "locality") and not (row.locality_id or row.branch_external_id):
            raise ValueError("Local coverage requires a verified locality")
        if row.coverage_scope == "branch" and not (row.store_reference or row.branch_external_id):
            raise ValueError("Branch coverage requires a source-attributed store reference")
        if row.availability != "unknown" and not row.availability_observed_at:
            raise ValueError("Live availability requires an observation date")
        if row.coverage_scope not in ("branch", "locality") and row.stock_units is not None:
            raise ValueError("Stock counts require local evidence")
        for legacy, original in monetary_fields:
            a, b = getattr(row, legacy), getattr(row, original)
            if a is not None and (row.currency != "CRC" or b not in (None, Decimal(a))):
                raise ValueError("Legacy CRC values must match the original currency and amount")
            if b is None and a is not None:
                setattr(row, original, Decimal(a))
            if row.currency == "CRC" and b is not None and b == b.to_integral_value():
                setattr(row, legacy, int(b))
    elif row.country_code != "CR" or row.currency != "CRC" or any(
        getattr(row, original) is not None for _, original in monetary_fields
    ):
        raise ValueError("Demo and research CSVs use the legacy CRC contract")
    expected_reuse, kind = CATEGORY_DETAILS[row.category]
    if expected_reuse is not None and row.reusable not in (None, expected_reuse):
        raise ValueError("Product category and reusability disagree")
    row.reusable = expected_reuse if row.reusable is None else row.reusable
    if row.unit_kind not in (kind, "kit") and row.category != "other":
        raise ValueError("Product category and unit kind disagree")
    if row.region_id and (len(row.region_id) > 64 or scope == "demo" and row.region_id not in REGIONS):
        raise ValueError("Unknown demo region or invalid region ID")
    if (row.price_crc == 0 or row.price_amount == 0) and (
        row.access_type == "retail"
        or row.price_type not in ("donated", "subsidized")
        or not (row.access_conditions or row.conditions)
    ):
        raise ValueError("Zero price requires documented free access and its conditions")
    if row.availability == "out_of_stock" and row.stock_units not in (0, None):
        raise ValueError("Out-of-stock records cannot have positive stock")
    if row.availability == "in_stock" and row.stock_units == 0:
        raise ValueError("In-stock records cannot have zero stock")
    if row.shipping_included is True and any(v not in (None, 0) for v in (row.delivery_fee_crc, row.delivery_fee_amount)):
        raise ValueError("Shipping inclusion and delivery fee disagree")
    if row.promotion_expires_at and row.price_type != "promo":
        raise ValueError("Promotion expiry requires price_type=promo")
    for url in (row.source_url, row.retailer_website, row.description_ref):
        verify_url(url, scope)
    return row


def read_rows(data: bytes):
    if len(data) > MAX_BYTES:
        raise ValueError("CSV exceeds the 2 MB limit")
    try:
        decoded = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV must use UTF-8") from None
    if "\x00" in decoded:
        raise ValueError("CSV contains NUL bytes")
    reader = csv.DictReader(io.StringIO(decoded, newline=""), strict=True)
    try:
        columns = reader.fieldnames or []
        if len(set(columns)) != len(columns) or REQUIRED - set(columns) or set(columns) - REQUIRED - OPTIONAL:
            raise ValueError("CSV headers do not match the catalogue template")
        for index, row in enumerate(reader, start=2):
            if index > MAX_ROWS + 1:
                raise ValueError("CSV exceeds the 2,000-row limit")
            yield index, row
    except csv.Error:
        raise ValueError("Malformed CSV") from None
