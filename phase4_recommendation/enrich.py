"""Enrich LLM picks with full candidate fields."""

from __future__ import annotations

from phase3_integrate.schema import CandidatePayload
from phase4_recommendation.schema import EnrichedRecommendation, LlmRecommendationItem


def enrich_recommendations(
    items: list[LlmRecommendationItem],
    candidate_by_id: dict[str, CandidatePayload],
) -> list[EnrichedRecommendation]:
    enriched: list[EnrichedRecommendation] = []
    for item in items:
        candidate = candidate_by_id.get(item.id)
        if candidate is None:
            continue
        enriched.append(
            EnrichedRecommendation(
                rank=item.rank,
                id=candidate.id,
                name=candidate.name,
                rating=candidate.rate,
                cost_for_two=candidate.cost_for_two,
                cuisines=candidate.cuisines,
                location=candidate.location,
                rest_type=candidate.rest_type,
                votes=candidate.votes,
                dish_liked=candidate.dish_liked,
                online_order=candidate.online_order,
                book_table=candidate.book_table,
                reason=item.reason,
            )
        )
    return enriched
