"""Rank candidates with Groq LLM and guardrails."""

from __future__ import annotations

import logging
import time
from typing import Optional

from phase3_integrate.schema import CandidatePayload
from phase4_recommendation.config import GroqConfig, load_config
from phase4_recommendation.enrich import enrich_recommendations
from phase4_recommendation.fallback_ranker import fallback_rank
from phase4_recommendation.groq_client import ChatClient, GroqChatClient, get_api_key
from phase4_recommendation.parser import (
    ParseError,
    parse_recommendations_response,
    validate_and_filter_items,
)
from phase4_recommendation.prompts import build_messages
from phase4_recommendation.schema import RecommendationResult

logger = logging.getLogger(__name__)


def _candidate_map(
    candidates: list[CandidatePayload],
) -> dict[str, CandidatePayload]:
    return {c.id: c for c in candidates}


def recommend_with_groq(
    candidates: list[CandidatePayload],
    city: str,
    max_price: int,
    top_k: Optional[int] = None,
    config: Optional[GroqConfig] = None,
    client: Optional[ChatClient] = None,
    api_key: Optional[str] = None,
    use_fallback_only: bool = False,
) -> RecommendationResult:
    """
    Select and rank Top-K restaurants using Groq, with fallback on failure.

    Pass `client` for tests, or `use_fallback_only=True` to skip the API.
    """
    cfg = config or load_config()
    k = top_k or cfg.top_k
    start = time.perf_counter()

    if not candidates:
        return RecommendationResult(
            city=city,
            max_price=max_price,
            top_k=k,
            message="No candidates to rank. Run Phase 3 integration first.",
        )

    by_id = _candidate_map(candidates)
    valid_ids = set(by_id.keys())
    candidate_dicts = [c.to_dict() for c in candidates]

    if use_fallback_only:
        return _build_fallback_result(
            candidates, city, max_price, k, cfg, start
        )

    chat_client = client
    if chat_client is None:
        key = api_key or get_api_key()
        if not key:
            logger.warning("GROQ_API_KEY missing; using fallback ranker.")
            return _build_fallback_result(
                candidates, city, max_price, k, cfg, start, model_note="no_api_key"
            )
        chat_client = GroqChatClient(api_key=key)

    raw_response = ""
    source = "groq"
    try:
        messages = build_messages(city, max_price, candidate_dicts, k)
        raw_response = chat_client.complete(messages, cfg)
        items = parse_recommendations_response(raw_response)
    except (ParseError, ValueError, KeyError) as first_error:
        logger.warning("Groq parse failed (%s); retrying once.", first_error)
        if cfg.retry_on_parse_failure:
            try:
                retry_messages = build_messages(
                    city, max_price, candidate_dicts, k, retry=True
                )
                raw_response = chat_client.complete(retry_messages, cfg)
                items = parse_recommendations_response(raw_response)
            except (ParseError, ValueError, KeyError) as retry_error:
                logger.warning("Groq retry failed (%s); using fallback.", retry_error)
                return _build_fallback_result(
                    candidates, city, max_price, k, cfg, start
                )
        else:
            return _build_fallback_result(
                candidates, city, max_price, k, cfg, start
            )

    filtered = validate_and_filter_items(
        items, valid_ids, by_id, max_price, k
    )
    if not filtered:
        return _build_fallback_result(
            candidates, city, max_price, k, cfg, start
        )

    restaurants = enrich_recommendations(filtered, by_id)
    elapsed_ms = (time.perf_counter() - start) * 1000

    return RecommendationResult(
        city=city,
        max_price=max_price,
        restaurants=restaurants,
        source=source,
        model=cfg.groq_model,
        top_k=k,
        latency_ms=elapsed_ms,
    )


def _build_fallback_result(
    candidates: list[CandidatePayload],
    city: str,
    max_price: int,
    top_k: int,
    cfg: GroqConfig,
    start: float,
    model_note: str = "",
) -> RecommendationResult:
    items = fallback_rank(candidates, top_k)
    by_id = _candidate_map(candidates)
    filtered = validate_and_filter_items(
        items, set(by_id.keys()), by_id, max_price, top_k
    )
    restaurants = enrich_recommendations(filtered, by_id)
    elapsed_ms = (time.perf_counter() - start) * 1000
    model = "fallback"
    if model_note:
        model = f"fallback ({model_note})"
    return RecommendationResult(
        city=city,
        max_price=max_price,
        restaurants=restaurants,
        source="fallback",
        model=model,
        top_k=top_k,
        latency_ms=elapsed_ms,
        message="Used fallback ranking (rate and votes).",
    )
