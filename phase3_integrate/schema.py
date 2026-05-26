"""Schemas for Phase 3 integration results and LLM payloads."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from phase2_user_input.schema import RecommendationRequest

DEFAULT_MAX_CANDIDATES = 80
DISH_LIKED_MAX_LENGTH = 120

LLM_PAYLOAD_FIELDS = (
    "id",
    "name",
    "rate",
    "votes",
    "cost_for_two",
    "cuisines",
    "location",
    "rest_type",
    "dish_liked",
    "online_order",
    "book_table",
)


@dataclass(frozen=True)
class CandidatePayload:
    """Compact restaurant record for Groq prompt (Phase 4)."""

    id: str
    name: str
    rate: Optional[float]
    votes: Optional[int]
    cost_for_two: int
    cuisines: str
    location: str
    rest_type: str
    dish_liked: str
    online_order: Optional[bool]
    book_table: Optional[bool]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "rate": self.rate,
            "votes": self.votes,
            "cost_for_two": self.cost_for_two,
            "cuisines": self.cuisines or "",
            "location": self.location or "",
            "rest_type": self.rest_type or "",
            "dish_liked": self.dish_liked,
            "online_order": self.online_order,
            "book_table": self.book_table,
        }


@dataclass
class IntegrationResult:
    """Output of Phase 3 integration."""

    request: RecommendationRequest
    candidates: list[CandidatePayload]
    total_matched: int
    truncated: bool
    filter_time_ms: float
    message: str = ""

    @property
    def is_empty(self) -> bool:
        return len(self.candidates) == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "city": self.request.city,
            "max_price": self.request.max_price,
            "total_matched": self.total_matched,
            "candidate_count": len(self.candidates),
            "truncated": self.truncated,
            "filter_time_ms": round(self.filter_time_ms, 2),
            "message": self.message,
            "candidates": [c.to_dict() for c in self.candidates],
        }


class IntegrationMessages:
    EMPTY = (
        'No restaurants in {city} with cost for two <= INR {max_price}. '
        "Try a higher budget or another city."
    )
