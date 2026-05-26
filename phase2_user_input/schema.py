"""Request models and validation messages for Phase 2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class RecommendationRequest:
    """Validated user input passed to Phase 3 integration."""

    city: str
    max_price: int

    def to_dict(self) -> dict[str, Any]:
        return {"city": self.city, "max_price": self.max_price}


@dataclass
class ValidationResult:
    """Outcome of validating raw user input."""

    request: Optional[RecommendationRequest] = None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.request is not None and not self.errors


class ValidationMessages:
    CITY_REQUIRED = "City is required."
    CITY_NOT_FOUND = (
        'No restaurants found for city "{city}". '
        "Run `python -m phase2_user_input list-cities` to see available cities."
    )
    PRICE_REQUIRED = "Max price (for two) is required."
    PRICE_INVALID = "Max price must be a positive whole number (INR for two people)."
    PRICE_TOO_LOW = (
        "Budget INR {max_price} is below the cheapest option in {city} "
        "(minimum INR {min_cost}). Try a higher budget."
    )
    CATALOG_MISSING = (
        "Processed restaurant data not found at {path}. "
        "Run Phase 1 first: `python -m phase1_data_input`"
    )
