"""Tests for fallback ranker."""

from phase4_recommendation.fallback_ranker import fallback_rank


class TestFallbackRank:
    def test_orders_by_rate_and_votes(self, sample_candidates):
        items = fallback_rank(sample_candidates, top_k=3)
        assert items[0].id == "b3"
        assert items[1].id == "b1"
        assert items[2].id == "b2"
        assert items[0].rank == 1

    def test_respects_top_k(self, sample_candidates):
        items = fallback_rank(sample_candidates, top_k=1)
        assert len(items) == 1
