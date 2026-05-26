"""Validate city and max price against the Phase 1 catalog."""

from __future__ import annotations

from typing import Optional, Union

from phase2_user_input.catalog import CityCatalog
from phase2_user_input.schema import (
    RecommendationRequest,
    ValidationMessages,
    ValidationResult,
)


def parse_max_price(raw: object) -> Optional[int]:
    """Parse max price from CLI string or number."""
    if raw is None:
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw if raw > 0 else None
    if isinstance(raw, float):
        if raw.is_integer() and raw > 0:
            return int(raw)
        return None

    text = str(raw).strip().replace(",", "").replace("₹", "")
    if not text:
        return None
    try:
        value = int(text)
    except ValueError:
        return None
    return value if value > 0 else None


def validate_user_input(
    city: object,
    max_price: object,
    catalog: CityCatalog,
) -> ValidationResult:
    """
    Validate user city and budget.

    Returns ValidationResult with request on success, errors otherwise.
    """
    result = ValidationResult()
    city_text = str(city).strip() if city is not None else ""
    price_value = parse_max_price(max_price)

    if not city_text:
        result.errors.append(ValidationMessages.CITY_REQUIRED)
    if price_value is None:
        result.errors.append(ValidationMessages.PRICE_INVALID if max_price not in (None, "") else ValidationMessages.PRICE_REQUIRED)

    if result.errors:
        return result

    canonical = catalog.resolve_city(city_text)
    if canonical is None:
        result.errors.append(
            ValidationMessages.CITY_NOT_FOUND.format(city=city_text)
        )
        return result

    stats = catalog.get_stats(canonical)
    if stats and price_value < stats.min_cost:
        result.warnings.append(
            ValidationMessages.PRICE_TOO_LOW.format(
                max_price=price_value,
                city=canonical,
                min_cost=stats.min_cost,
            )
        )

    result.request = RecommendationRequest(city=canonical, max_price=price_value)
    return result


def validate_from_dict(
    data: dict[str, object],
    catalog: CityCatalog,
) -> ValidationResult:
    """Validate a dict with 'city' and 'max_price' keys."""
    return validate_user_input(
        city=data.get("city"),
        max_price=data.get("max_price"),
        catalog=catalog,
    )
