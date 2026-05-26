"""Prompt templates for Groq restaurant ranking."""

from __future__ import annotations

import json
from typing import Any

SYSTEM_PROMPT = (
    "You are a restaurant recommender for Zomato data in India. "
    "You may ONLY choose restaurants from the candidate list provided. "
    "Do not invent restaurant IDs or names. "
    "Respond with valid JSON only, no markdown, no extra text. "
    'Use this exact schema: {"recommendations": [{"id": "...", "rank": 1, "reason": "..."}]}'
)

RETRY_USER_SUFFIX = (
    "\n\nIMPORTANT: Return ONLY valid JSON matching the schema. No markdown fences."
)


def build_user_prompt(
    city: str,
    max_price: int,
    candidates: list[dict[str, Any]],
    top_k: int,
) -> str:
    payload = {
        "user_context": {
            "city": city,
            "max_price_inr_for_two": max_price,
            "top_k": top_k,
        },
        "candidates": candidates,
        "task": (
            f"Pick the top {top_k} restaurants ordered best-first. "
            "Prefer high rating, strong votes, good value within budget, "
            "and cuisine diversity when scores are similar. "
            "Each reason must be one short sentence."
        ),
    }
    return json.dumps(payload, indent=2)


def build_messages(
    city: str,
    max_price: int,
    candidates: list[dict[str, Any]],
    top_k: int,
    retry: bool = False,
) -> list[dict[str, str]]:
    user_content = build_user_prompt(city, max_price, candidates, top_k)
    if retry:
        user_content += RETRY_USER_SUFFIX
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
