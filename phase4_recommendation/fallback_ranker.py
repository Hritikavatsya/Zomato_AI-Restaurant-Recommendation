"""Deterministic fallback when Groq is unavailable or response fails."""

from __future__ import annotations

from phase3_integrate.schema import CandidatePayload
from phase4_recommendation.schema import LlmRecommendationItem


def fallback_rank(
    candidates: list[CandidatePayload],
    top_k: int,
) -> list[LlmRecommendationItem]:
    """Sort by rate then votes; assign ranks and default reasons."""

    def sort_key(c: CandidatePayload) -> tuple[float, int, int]:
        rate = c.rate if c.rate is not None else -1.0
        votes = c.votes if c.votes is not None else 0
        return (rate, votes, -c.cost_for_two)

    ordered = sorted(candidates, key=sort_key, reverse=True)[:top_k]
    results: list[LlmRecommendationItem] = []
    for idx, candidate in enumerate(ordered):
        rate_text = f"{candidate.rate}/5" if candidate.rate is not None else "unrated"
        reason = (
            f"Ranked by rating ({rate_text}) and popularity "
            f"({candidate.votes or 0} votes) within your budget."
        )
        results.append(
            LlmRecommendationItem(
                id=candidate.id,
                rank=idx + 1,
                reason=reason,
            )
        )
    return results
