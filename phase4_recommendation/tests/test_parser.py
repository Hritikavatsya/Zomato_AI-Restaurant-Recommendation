"""Tests for Groq response parsing and validation."""

import json

import pytest

from phase3_integrate.schema import CandidatePayload
from phase4_recommendation.parser import (
    ParseError,
    extract_json_text,
    parse_recommendations_response,
    validate_and_filter_items,
)


class TestExtractJson:
    def test_plain_json(self):
        raw = '{"recommendations": []}'
        assert extract_json_text(raw).startswith("{")

    def test_markdown_fence(self):
        raw = '```json\n{"recommendations": [{"id": "a", "rank": 1, "reason": "x"}]}\n```'
        parsed = parse_recommendations_response(raw)
        assert parsed[0].id == "a"


class TestParseRecommendations:
    def test_parses_valid_response(self, groq_json_response):
        items = parse_recommendations_response(groq_json_response)
        assert len(items) == 2
        assert items[0].id == "b3"
        assert items[0].rank == 1

    def test_invalid_json_raises(self):
        with pytest.raises(ParseError):
            parse_recommendations_response("not json")

    def test_missing_key_raises(self):
        with pytest.raises(ParseError):
            parse_recommendations_response('{"items": []}')


class TestValidateAndFilter:
    def test_drops_unknown_ids(self, sample_candidates):
        by_id = {c.id: c for c in sample_candidates}
        items = parse_recommendations_response(
            json.dumps(
                {
                    "recommendations": [
                        {"id": "fake", "rank": 1, "reason": "bad"},
                        {"id": "b1", "rank": 2, "reason": "ok"},
                    ]
                }
            )
        )
        filtered = validate_and_filter_items(
            items, set(by_id.keys()), by_id, max_price=800, top_k=10
        )
        assert len(filtered) == 1
        assert filtered[0].id == "b1"

    def test_drops_over_budget(self, sample_candidates):
        by_id = {c.id: c for c in sample_candidates}
        over = CandidatePayload(
            id="x",
            name="Expensive",
            rate=5.0,
            votes=100,
            cost_for_two=2000,
            cuisines="X",
            location="Y",
            rest_type="Z",
            dish_liked="",
            online_order=None,
            book_table=None,
        )
        by_id["x"] = over
        items = parse_recommendations_response(
            json.dumps(
                {
                    "recommendations": [
                        {"id": "x", "rank": 1, "reason": "too costly"},
                    ]
                }
            )
        )
        filtered = validate_and_filter_items(
            items, set(by_id.keys()), by_id, max_price=800, top_k=10
        )
        assert len(filtered) == 0
