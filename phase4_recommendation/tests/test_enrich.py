"""Tests for recommendation enrichment."""

from phase4_recommendation.enrich import enrich_recommendations
from phase4_recommendation.schema import LlmRecommendationItem


class TestEnrich:
    def test_enriches_fields(self, sample_candidates):
        by_id = {c.id: c for c in sample_candidates}
        items = [
            LlmRecommendationItem(id="b1", rank=1, reason="Great spot."),
        ]
        enriched = enrich_recommendations(items, by_id)
        assert enriched[0].name == "Jalsa"
        assert enriched[0].cost_for_two == 800
        assert enriched[0].reason == "Great spot."
