"""Tests for Groq ranker with mocked client."""

import json

from phase4_recommendation.config import GroqConfig
from phase4_recommendation.groq_client import MockChatClient
from phase4_recommendation.groq_ranker import recommend_with_groq


class TestRecommendWithGroq:
    def test_mock_groq_response(self, sample_candidates, groq_json_response):
        client = MockChatClient(groq_json_response)
        result = recommend_with_groq(
            sample_candidates,
            city="Bangalore",
            max_price=800,
            top_k=2,
            config=GroqConfig(retry_on_parse_failure=False),
            client=client,
        )
        assert result.source == "groq"
        assert result.total == 2
        assert result.restaurants[0].id == "b3"
        assert result.restaurants[0].reason
        assert len(client.calls) == 1

    def test_fallback_on_bad_json(self, sample_candidates):
        client = MockChatClient("Sorry, I cannot do that.")
        result = recommend_with_groq(
            sample_candidates,
            city="Bangalore",
            max_price=800,
            top_k=2,
            config=GroqConfig(retry_on_parse_failure=True),
            client=client,
        )
        assert result.source == "fallback"
        assert result.total == 2
        assert len(client.calls) == 2

    def test_fallback_only_flag(self, sample_candidates):
        result = recommend_with_groq(
            sample_candidates,
            city="Bangalore",
            max_price=800,
            top_k=2,
            use_fallback_only=True,
        )
        assert result.source == "fallback"
        assert result.total == 2

    def test_no_api_key_uses_fallback(self, sample_candidates, monkeypatch):
        monkeypatch.delenv("GROQ_API_KEY", raising=False)
        result = recommend_with_groq(
            sample_candidates,
            city="Bangalore",
            max_price=800,
            top_k=2,
        )
        assert result.source == "fallback"

    def test_empty_candidates(self):
        result = recommend_with_groq([], city="Bangalore", max_price=800)
        assert result.total == 0
        assert "No candidates" in result.message

    def test_hallucinated_id_uses_fallback_or_filters(self, sample_candidates):
        bad = json.dumps(
            {
                "recommendations": [
                    {"id": "unknown", "rank": 1, "reason": "fake"},
                ]
            }
        )
        client = MockChatClient(bad)
        result = recommend_with_groq(
            sample_candidates,
            city="Bangalore",
            max_price=800,
            top_k=3,
            config=GroqConfig(retry_on_parse_failure=False),
            client=client,
        )
        assert result.source == "fallback"
        assert result.total >= 1

    def test_to_dict(self, sample_candidates, groq_json_response):
        client = MockChatClient(groq_json_response)
        result = recommend_with_groq(
            sample_candidates,
            city="Bangalore",
            max_price=800,
            client=client,
        )
        data = result.to_dict()
        assert data["city"] == "Bangalore"
        assert "restaurants" in data
