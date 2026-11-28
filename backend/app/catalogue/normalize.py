import hashlib
import json
import re
import unicodedata
from datetime import UTC, datetime

CATEGORY_DETAILS = {
    "disposable_pad": (False, "pad"),
    "reusable_pad": (True, "pad"),
    "tampon": (False, "tampon"),
    "menstrual_cup": (True, "cup"),
    "menstrual_disc": (None, "disc"),
    "period_underwear": (True, "garment"),
    "pantyliner": (None, "liner"),
    "menstrual_kit": (None, "kit"),
    "other": (None, "other"),
}


def normalized(value: str | None) -> str:
    value = unicodedata.normalize("NFKD", (value or "").casefold())
    return " ".join("".join(char for char in value if not unicodedata.combining(char)).split())


def key(*parts) -> str:
    data = json.dumps(parts, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def product_identity(name, brand, category, reusable, absorbency=None, size=None, wings=None) -> str:
    return key("product", normalized(brand), normalized(name), category, reusable, absorbency, size, wings)


def variant_identity(product, label, quantity, kind, size=None) -> str:
    return key("variant", product, normalized(label), quantity, kind, size)


def as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def parse_instant(value: str) -> datetime | None:
    if not value:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?(Z|[+-]\d{2}:\d{2})", value):
        raise ValueError("Use an ISO 8601 timestamp with a timezone")
    try:
        return datetime.fromisoformat(value).astimezone(UTC)
    except ValueError:
        raise ValueError("Invalid timestamp") from None


def parse_price(value: str, locale: str | None = None) -> int | None:
    if not value:
        return None
    digits = value.removeprefix("₡").strip()
    if not re.fullmatch(r"[0-9]+", digits):
        separator = {"es-CR": ".", "en-US": ","}.get(locale)
        if not separator or not re.fullmatch(r"[0-9]{1,3}(" + re.escape(separator) + r"[0-9]{3})+", digits):
            raise ValueError("Use whole CRC or specify the locale for grouped thousands")
        digits = digits.replace(separator, "")
    if len(digits.lstrip("0")) > 9 or int(digits) > 100_000_000:
        raise ValueError("Price exceeds the supported CRC range")
    return int(digits)


def gtin14(value: str) -> str | None:
    if not value:
        return None
    if len(value) not in {8, 12, 13, 14} or not re.fullmatch(r"[0-9]+", value):
        raise ValueError("Use an 8-, 12-, 13- or 14-digit GTIN")
    total = sum(int(digit) * (3 if i % 2 == 0 else 1) for i, digit in enumerate(reversed(value[:-1])))
    if (-total % 10) != int(value[-1]):
        raise ValueError("Invalid GTIN checksum")
    return value.zfill(14)
