"""T1–T3: parsing helpers. Rules: TASKS.md and DATASET.md."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

TASHKENT = dt.timezone(dt.timedelta(hours=5))


def parse_amount(value) -> Decimal | None:
    """T1. A money string (or int/Decimal) -> Decimal with exactly 2 decimals, None if empty, ValueError if invalid."""
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in ("", "-", "n/a", "na", "null", "none"):
        return None

    for junk in ("so'm", "som", "uzs", "usd", "kzt", "$"):
        text = text.replace(junk, "")
    text = "".join(text.split())

    both = "." in text and "," in text
    parts = text.replace(",", ".").split(".")
    cents = "00"
    if both or (len(parts) == 2 and len(parts[-1]) in (1, 2)):
        cents = parts[-1]
        parts = parts[:-1]

    if len(parts) > 1 and len(parts[0].removeprefix("-")) > 3:
        raise ValueError(f"bad amount: {value}")
    for part in parts[1:]:
        if len(part) != 3:
            raise ValueError(f"bad amount: {value}")

    whole = "".join(parts)
    if not whole.removeprefix("-").isdigit() or not cents.isdigit() or len(cents) > 2:
        raise ValueError(f"bad amount: {value}")

    return Decimal(whole + "." + cents).quantize(Decimal("0.01"))


def parse_datetime(value) -> dt.datetime | None:
    """T2. Any supported timestamp -> NAIVE datetime in Tashkent local time (UTC+5). None if empty."""
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None

    if text.isdigit() and 9 <= len(text) <= 11:
        return dt.datetime(1970, 1, 1) + dt.timedelta(seconds=int(text), hours=5)

    for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%m/%d/%Y %H:%M:%S"):
        try:
            return dt.datetime.strptime(text, fmt)
        except ValueError:
            pass

    if ":" not in text:
        raise ValueError(f"bad datetime: {value}")
    result = dt.datetime.fromisoformat(text)
    if result.tzinfo is not None:
        result = result.astimezone(TASHKENT).replace(tzinfo=None)
    return result


def parse_date(value) -> dt.date | None:
    """T2. YYYY-MM-DD, DD.MM.YYYY or MM/DD/YYYY -> date. None if empty."""
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None

    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"bad date: {value}")


def parse_weight(value) -> float | None:
    """T3. '1.5', '1,5', '2.25 kg', '1500g' -> kilograms rounded to 3 decimals. None if empty."""
    if value is None:
        return None
    text = str(value).strip().lower()
    if text == "":
        return None

    divider = 1
    if text.endswith("kg"):
        text = text[:-2]
    elif text.endswith("g"):
        text = text[:-1]
        divider = 1000

    text = text.strip().replace(",", ".")
    for ch in text:
        if ch not in "0123456789.-":
            raise ValueError(f"bad weight: {value}")

    return round(float(text) / divider, 3)


def normalize_phone(value) -> str | None:
    """T3. Any Uzbek phone spelling -> '+998XXXXXXXXX', or None if it isn't a valid Uzbek number."""
    digits = ""
    for ch in str(value):
        if(ch in "0123456789"):
            digits += ch
    if len(digits) == 12 and digits.startswith("998"):
        return "+" + digits
    if len(digits) == 9:
        return "+998" + digits
    if len(digits) == 10 and digits.startswith("8"):
        return "+998" + digits[-9:]
    return None
