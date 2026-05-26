"""Unit tests for Phase 1 field transformers."""

import pytest

from phase1_data_input.transformers import (
    extract_city_from_address,
    normalize_city,
    parse_cost,
    parse_rate,
    parse_votes,
    yes_no_to_bool,
)


class TestParseRate:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("4.1/5", 4.1),
            ("4.5/5", 4.5),
            ("3", 3.0),
            ("NEW", None),
            ("-", None),
            ("", None),
            (None, None),
        ],
    )
    def test_parse_rate(self, raw, expected):
        assert parse_rate(raw) == expected


class TestParseCost:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("800", 800),
            ("1,200", 1200),
            ("₹ 500 for two", 500),
            ("", None),
            ("NA", None),
            (None, None),
        ],
    )
    def test_parse_cost(self, raw, expected):
        assert parse_cost(raw) == expected


class TestParseVotes:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("775", 775),
            ("1,200", 1200),
            ("", None),
            (None, None),
        ],
    )
    def test_parse_votes(self, raw, expected):
        assert parse_votes(raw) == expected


class TestExtractCity:
    def test_last_segment_after_comma(self):
        address = "942, 21st Main Road, Banashankari, Bangalore"
        assert extract_city_from_address(address) == "Bangalore"

    def test_mumbai_in_address(self):
        assert extract_city_from_address("Linking Road, Bandra West, Mumbai") == "Mumbai"

    def test_bengaluru_alias(self):
        assert extract_city_from_address("MG Road, Bengaluru") == "Bangalore"

    def test_empty_address(self):
        assert extract_city_from_address("") is None
        assert extract_city_from_address(None) is None

    def test_known_metro_in_middle(self):
        address = "Sector 29, Gurgaon, Haryana"
        assert extract_city_from_address(address) == "Gurgaon"


class TestNormalizeCity:
    def test_bengaluru_maps_to_bangalore(self):
        assert normalize_city("bengaluru") == "Bangalore"

    def test_title_case(self):
        assert normalize_city("mumbai") == "Mumbai"


class TestYesNoToBool:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("Yes", True),
            ("No", False),
            ("yes", True),
            ("", None),
        ],
    )
    def test_yes_no(self, raw, expected):
        assert yes_no_to_bool(raw) == expected
