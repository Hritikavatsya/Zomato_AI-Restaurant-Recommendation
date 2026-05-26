"""End-to-end Phase 2 → 3 → 4 pipeline helper."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from phase2_user_input.catalog import load_catalog
from phase2_user_input.validators import validate_user_input
from phase3_integrate.candidate_builder import integrate_request
from phase4_recommendation.config import GroqConfig, load_config
from phase4_recommendation.groq_client import ChatClient
from phase4_recommendation.groq_ranker import recommend_with_groq
from phase4_recommendation.schema import RecommendationResult


def run_recommendation_pipeline(
    city: str,
    max_price: object,
    parquet_path: Optional[Path] = None,
    config: Optional[GroqConfig] = None,
    client: Optional[ChatClient] = None,
    use_fallback_only: bool = False,
) -> RecommendationResult:
    """Validate input, integrate candidates, rank with Groq."""
    catalog = load_catalog(parquet_path)
    validation = validate_user_input(city, max_price, catalog)
    if not validation.ok or validation.request is None:
        raise ValueError("; ".join(validation.errors))

    integration = integrate_request(
        validation.request,
        parquet_path=parquet_path,
        max_candidates=(config or load_config()).max_candidates_for_llm,
    )
    if integration.is_empty:
        return RecommendationResult(
            city=validation.request.city,
            max_price=validation.request.max_price,
            message=integration.message,
        )

    return recommend_with_groq(
        integration.candidates,
        city=validation.request.city,
        max_price=validation.request.max_price,
        config=config,
        client=client,
        use_fallback_only=use_fallback_only,
    )
