"""Schemas for Phase 4 recommendation output."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

SourceType = Literal["groq", "fallback"]


@dataclass(frozen=True)
class LlmRecommendationItem:
    """Single pick from Groq JSON response."""

    id: str
    rank: int
    reason: str


@dataclass
class EnrichedRecommendation:
    """Restaurant recommendation enriched for Phase 5 display."""

    rank: int
    id: str
    name: str
    rating: Optional[float]
    cost_for_two: int
    cuisines: str
    location: str
    rest_type: str
    votes: Optional[int]
    dish_liked: str
    online_order: Optional[bool]
    book_table: Optional[bool]
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "id": self.id,
            "name": self.name,
            "rating": self.rating,
            "cost_for_two": self.cost_for_two,
            "cuisines": self.cuisines,
            "location": self.location,
            "rest_type": self.rest_type,
            "votes": self.votes,
            "dish_liked": self.dish_liked,
            "online_order": self.online_order,
            "book_table": self.book_table,
            "reason": self.reason,
        }


@dataclass
class RecommendationResult:
    """Final Phase 4 output."""

    city: str
    max_price: int
    restaurants: list[EnrichedRecommendation] = field(default_factory=list)
    source: SourceType = "fallback"
    model: str = ""
    top_k: int = 10
    latency_ms: float = 0.0
    message: str = ""

    @property
    def total(self) -> int:
        return len(self.restaurants)

    def to_dict(self) -> dict[str, Any]:
        return {
            "city": self.city,
            "max_price": self.max_price,
            "total": self.total,
            "source": self.source,
            "model": self.model,
            "top_k": self.top_k,
            "latency_ms": round(self.latency_ms, 2),
            "message": self.message,
            "restaurants": [r.to_dict() for r in self.restaurants],
        }
