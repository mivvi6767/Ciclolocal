from datetime import datetime
from decimal import Decimal

from app.catalogue.models import PriceObservation
from app.catalogue.normalize import as_utc
from app.schemas import Listing, PriceStatus
from app.services.catalog import age_status


def unit_price(price: Decimal | int | None, quantity: int | None) -> Decimal | None:
    return Decimal(price) / quantity if price is not None and quantity else None


def price_status(price: PriceObservation | None, now: datetime, stale_days: int) -> PriceStatus:
    if price is None or (price.price_crc is None and price.price_amount is None):
        return "unknown"
    expiry = as_utc(price.promotion_expires_at)
    if price.price_type == "promo" and expiry and expiry <= now:
        return "expired"
    verification = age_status(as_utc(price.observed_at), now, stale_days)
    if verification:
        return "stale" if verification == "outdated" else "unverified"
    if (price.price_type == "promo" and expiry is None) or price.conditions:
        return "conditional"
    return "current"


def payable(listing: Listing, count: int | None, delivery: bool) -> tuple[int | None, int | None]:
    if count is None or listing.price_crc is None:
        return None, None
    subtotal = count * listing.price_crc
    delivery_fee = 0
    if delivery and listing.shipping_included is not True:
        delivery_fee = listing.delivery_fee_crc
    if listing.tax_included is not True or listing.mandatory_fee_crc is None or delivery_fee is None:
        return subtotal, None
    return subtotal, subtotal + listing.mandatory_fee_crc + delivery_fee


def payable_original(listing: Listing, count: int | None, delivery: bool) -> tuple[Decimal | None, Decimal | None]:
    if count is None or listing.price_amount is None:
        return None, None
    subtotal = count * listing.price_amount
    delivery_fee = listing.delivery_fee_amount if delivery and listing.shipping_included is not True else Decimal(0)
    if listing.tax_included is not True or listing.mandatory_fee_amount is None or delivery_fee is None:
        return subtotal, None
    return subtotal, subtotal + listing.mandatory_fee_amount + delivery_fee
