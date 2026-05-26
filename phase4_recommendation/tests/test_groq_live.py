"""Live Groq API tests — run only when GROQ_API_KEY is set.

Run:
  python -m pytest phase4_recommendation/tests/test_groq_live.py -m groq_live -v
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from phase1_data_input.ingest import DEFAULT_PROCESSED_DIR
from phase1_data_input.schema import DEFAULT_PARQUET_NAME
from phase4_recommendation.config import GroqConfig
from phase4_recommendation.groq_ranker import recommend_with_groq
from phase4_recommendation.pipeline import run_recommendation_pipeline


def _load_groq_key() -> str | None:
    try:
        from dotenv import load_dotenv

        root = Path(__file__).resolve().parents[2]
        load_dotenv(root / ".env")
        load_dotenv(root / "phase4_recommendation" / ".env")
    except ImportError:
        pass
    return os.getenv("GROQ_API_KEY")


def _has_real_groq_key() -> bool:
    key = _load_groq_key()
    return bool(key) and key != "your_groq_api_key_here" and key.startswith("gsk_")


LIVE_CONFIG = GroqConfig(
    groq_model="llama-3.1-8b-instant",
    temperature=0.2,
    max_tokens=1024,
    top_k=3,
    max_candidates_for_llm=15,
    retry_on_parse_failure=True,
)


@pytest.mark.groq_live
@pytest.mark.skipif(
    not _has_real_groq_key(),
    reason="Set GROQ_API_KEY=gsk_... in project .env (see phase4_recommendation/.env.example)",
)
class TestGroqLiveAPI:
    """Verify real Groq LLM ranking (not fallback)."""

    def test_live_groq_returns_ranked_recommendations(self, sample_candidates):
        """Groq must return source=groq with ranked rows and non-empty reasons."""
        result = recommend_with_groq(
            sample_candidates,
            city="Bangalore",
            max_price=800,
            config=LIVE_CONFIG,
        )
        assert result.source == "groq", (
            f"Expected Groq API, got source={result.source!r} "
            f"(model={result.model!r}). Check GROQ_API_KEY."
        )
        assert 1 <= result.total <= LIVE_CONFIG.top_k
        assert result.latency_ms > 0
        for row in result.restaurants:
            assert row.rank >= 1
            assert row.name
            assert len(row.reason) > 5

    def test_live_groq_only_uses_candidate_ids_within_budget(self, sample_candidates):
        """No hallucinated restaurants; all costs within max_price."""
        valid_ids = {c.id for c in sample_candidates}
        result = recommend_with_groq(
            sample_candidates,
            city="Bangalore",
            max_price=800,
            config=LIVE_CONFIG,
        )
        assert result.source == "groq"
        assert result.total >= 1
        for row in result.restaurants:
            assert row.id in valid_ids, f"Unknown id {row.id!r} from LLM"
            assert row.cost_for_two <= 800

    def test_live_pipeline_bangalore_integration(self):
        """End-to-end: Phase 2 validate → Phase 3 filter → Phase 4 Groq."""
        parquet = DEFAULT_PROCESSED_DIR / DEFAULT_PARQUET_NAME
        if not parquet.exists():
            pytest.skip("Phase 1 parquet missing; run: python -m phase1_data_input")

        result = run_recommendation_pipeline(
            city="Bangalore",
            max_price=800,
            parquet_path=parquet,
            config=LIVE_CONFIG,
        )
        assert result.source == "groq", (
            f"Pipeline used {result.source!r} instead of groq: {result.message}"
        )
        assert result.total >= 1
        assert result.city == "Bangalore"
        assert result.max_price == 800
        names = [r.name for r in result.restaurants]
        assert all(isinstance(n, str) and n for n in names)
