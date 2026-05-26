"""Parse and validate Groq JSON responses."""

from __future__ import annotations

import json
import re
from typing import Any

from phase4_recommendation.schema import LlmRecommendationItem

JSON_BLOCK_PATTERN = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


class ParseError(ValueError):
    """Raised when LLM output cannot be parsed."""


def extract_json_text(raw: str) -> str:
    """Strip markdown fences and whitespace from model output."""
    text = raw.strip()
    match = JSON_BLOCK_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


def parse_recommendations_response(raw: str) -> list[LlmRecommendationItem]:
    """Parse Groq response into ranked recommendation items."""
    try:
        data = json.loads(extract_json_text(raw))
    except json.JSONDecodeError as exc:
        raise ParseError(f"Invalid JSON from model: {exc}") from exc

    if not isinstance(data, dict) or "recommendations" not in data:
        raise ParseError("Response missing 'recommendations' key.")

    items = data["recommendations"]
    if not isinstance(items, list):
        raise ParseError("'recommendations' must be a list.")

    parsed: list[LlmRecommendationItem] = []
    for entry in items:
        if not isinstance(entry, dict):
            continue
        item_id = str(entry.get("id", "")).strip()
        if not item_id:
            continue
        rank = int(entry.get("rank", len(parsed) + 1))
        reason = str(entry.get("reason", "")).strip() or "Recommended based on rating and popularity."
        parsed.append(LlmRecommendationItem(id=item_id, rank=rank, reason=reason))

    if not parsed:
        raise ParseError("No valid recommendations in response.")

    parsed.sort(key=lambda x: x.rank)
    return parsed


def validate_and_filter_items(
    items: list[LlmRecommendationItem],
    valid_ids: set[str],
    candidate_by_id: dict[str, Any],
    max_price: int,
    top_k: int,
) -> list[LlmRecommendationItem]:
    """
    Drop hallucinated IDs and rows that violate budget.
    Re-rank sequentially after filtering.
    """
    filtered: list[LlmRecommendationItem] = []
    seen: set[str] = set()

    for item in items:
        if item.id not in valid_ids or item.id in seen:
            continue
        candidate = candidate_by_id[item.id]
        if candidate.cost_for_two > max_price:
            continue
        seen.add(item.id)
        filtered.append(item)
        if len(filtered) >= top_k:
            break

    return [
        LlmRecommendationItem(id=item.id, rank=idx + 1, reason=item.reason)
        for idx, item in enumerate(filtered)
    ]
