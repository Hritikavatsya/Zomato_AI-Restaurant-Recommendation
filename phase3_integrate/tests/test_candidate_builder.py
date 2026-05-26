"""Tests for Phase 3 filtering and payload building."""

import pandas as pd

from phase2_user_input.schema import RecommendationRequest
from phase3_integrate.candidate_builder import (
    build_candidate_payloads,
    filter_restaurants,
    get_candidates,
    integrate_request,
    pretruncate_for_llm,
)
from phase3_integrate.schema import DISH_LIKED_MAX_LENGTH, LLM_PAYLOAD_FIELDS


class TestFilterRestaurants:
    def test_filters_by_city_and_max_price(self, sample_restaurants_df):
        result = filter_restaurants(sample_restaurants_df, "Bangalore", 800)
        names = set(result["name"])
        assert names == {"Jalsa", "Budget Bites"}
        assert "Premium Palace" not in names

    def test_excludes_other_cities(self, sample_restaurants_df):
        result = filter_restaurants(sample_restaurants_df, "Mumbai", 800)
        assert len(result) == 1
        assert result.iloc[0]["name"] == "Sea View Cafe"

    def test_min_price(self, sample_restaurants_df):
        result = filter_restaurants(sample_restaurants_df, "Bangalore", 800, min_price=500)
        assert len(result) == 1
        assert result.iloc[0]["name"] == "Jalsa"

    def test_empty_when_budget_too_low(self, sample_restaurants_df):
        result = filter_restaurants(sample_restaurants_df, "Bangalore", 100)
        assert len(result) == 0


class TestPretruncate:
    def test_no_truncate_when_under_cap(self, sample_restaurants_df):
        filtered = filter_restaurants(sample_restaurants_df, "Bangalore", 2000)
        out, truncated = pretruncate_for_llm(filtered, max_candidates=80)
        assert len(out) == len(filtered)
        assert truncated is False

    def test_truncates_and_sorts_by_votes(self):
        rows = []
        for i in range(100):
            rows.append(
                {
                    "restaurant_id": f"id{i}",
                    "name": f"R{i}",
                    "address": "x",
                    "city_normalized": "Bangalore",
                    "location": "loc",
                    "cost_for_two": 500,
                    "rate": 3.0 + (i % 5) * 0.1,
                    "votes": i,
                    "cuisines": "Indian",
                    "dish_liked": "x",
                    "rest_type": "Casual",
                    "online_order": True,
                    "book_table": False,
                    "url": "",
                }
            )
        df = pd.DataFrame(rows)
        out, truncated = pretruncate_for_llm(df, max_candidates=10)
        assert truncated is True
        assert len(out) == 10
        assert out.iloc[0]["votes"] == 99


class TestCandidatePayloads:
    def test_payload_fields(self, sample_restaurants_df, bangalore_request):
        result = integrate_request(bangalore_request, df=sample_restaurants_df)
        assert len(result.candidates) == 2
        payload = result.candidates[0].to_dict()
        assert list(payload.keys()) == list(LLM_PAYLOAD_FIELDS)

    def test_dish_liked_truncated(self, sample_restaurants_df):
        long_dish = "x" * 200
        df = sample_restaurants_df.copy()
        df.loc[df["name"] == "Jalsa", "dish_liked"] = long_dish
        payloads = build_candidate_payloads(filter_restaurants(df, "Bangalore", 800))
        jalsa = next(p for p in payloads if p.name == "Jalsa")
        assert len(jalsa.dish_liked) <= DISH_LIKED_MAX_LENGTH
        assert jalsa.dish_liked.endswith("...")


class TestIntegrateRequest:
    def test_integration_counts(self, sample_restaurants_df, bangalore_request):
        result = integrate_request(bangalore_request, df=sample_restaurants_df)
        assert result.total_matched == 2
        assert len(result.candidates) == 2
        assert result.truncated is False
        assert not result.is_empty
        assert result.message == ""

    def test_empty_integration_message(self, sample_restaurants_df):
        request = RecommendationRequest(city="Bangalore", max_price=50)
        result = integrate_request(request, df=sample_restaurants_df)
        assert result.is_empty
        assert "No restaurants" in result.message

    def test_get_candidates_api(self, sample_restaurants_df):
        result = get_candidates("Mumbai", 700, df=sample_restaurants_df)
        assert result.candidates[0].name == "Sea View Cafe"

    def test_filter_time_recorded(self, sample_restaurants_df, bangalore_request):
        result = integrate_request(bangalore_request, df=sample_restaurants_df)
        assert result.filter_time_ms >= 0

    def test_to_dict_shape(self, sample_restaurants_df, bangalore_request):
        data = integrate_request(bangalore_request, df=sample_restaurants_df).to_dict()
        assert data["city"] == "Bangalore"
        assert data["candidate_count"] == 2
        assert "candidates" in data

    def test_latency_under_200ms_on_fixture(self, sample_restaurants_df, bangalore_request):
        result = integrate_request(bangalore_request, df=sample_restaurants_df)
        assert result.filter_time_ms < 200
