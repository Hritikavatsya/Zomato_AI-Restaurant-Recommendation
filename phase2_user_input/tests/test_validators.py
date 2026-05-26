"""Tests for Phase 2 input validation."""

import pytest

from phase2_user_input.schema import RecommendationRequest
from phase2_user_input.validators import (
    parse_max_price,
    validate_from_dict,
    validate_user_input,
)


class TestParseMaxPrice:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("800", 800),
            ("1,200", 1200),
            ("₹500", 500),
            (800, 800),
            (0, None),
            ("-10", None),
            ("abc", None),
            ("", None),
            (None, None),
        ],
    )
    def test_parse_max_price(self, raw, expected):
        assert parse_max_price(raw) == expected


class TestValidateUserInput:
    def test_valid_request(self, sample_catalog):
        result = validate_user_input("bangalore", "800", sample_catalog)
        assert result.ok
        assert result.request == RecommendationRequest(city="Bangalore", max_price=800)
        assert result.errors == []

    def test_city_case_insensitive(self, sample_catalog):
        result = validate_user_input("MUMBAI", 1500, sample_catalog)
        assert result.request.city == "Mumbai"
        assert result.request.max_price == 1500

    def test_unknown_city_fails(self, sample_catalog):
        result = validate_user_input("Delhi", 800, sample_catalog)
        assert not result.ok
        assert any("No restaurants found" in e for e in result.errors)

    def test_empty_city_fails(self, sample_catalog):
        result = validate_user_input("", 800, sample_catalog)
        assert not result.ok
        assert "City is required" in result.errors[0]

    def test_missing_price_fails(self, sample_catalog):
        result = validate_user_input("Bangalore", "", sample_catalog)
        assert not result.ok
        assert any("required" in e.lower() or "positive" in e.lower() for e in result.errors)

    def test_invalid_price_fails(self, sample_catalog):
        result = validate_user_input("Bangalore", "free", sample_catalog)
        assert not result.ok

    def test_price_below_city_minimum_warns(self, sample_catalog):
        result = validate_user_input("Bangalore", 100, sample_catalog)
        assert result.ok
        assert len(result.warnings) == 1
        assert "below the cheapest" in result.warnings[0]

    def test_price_within_range_no_warning(self, sample_catalog):
        result = validate_user_input("Bangalore", 500, sample_catalog)
        assert result.ok
        assert result.warnings == []

    def test_validate_from_dict(self, sample_catalog):
        result = validate_from_dict(
            {"city": "Mumbai", "max_price": 2000},
            sample_catalog,
        )
        assert result.request.max_price == 2000

    def test_request_to_dict(self, sample_catalog):
        result = validate_user_input("Bangalore", 800, sample_catalog)
        assert result.request.to_dict() == {"city": "Bangalore", "max_price": 800}
