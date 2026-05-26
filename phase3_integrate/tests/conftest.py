"""Fixtures for Phase 3 tests."""

from __future__ import annotations

import pandas as pd
import pytest

from phase2_user_input.schema import RecommendationRequest


@pytest.fixture
def sample_restaurants_df() -> pd.DataFrame:
    """Restaurants across Bangalore and Mumbai with varied costs."""
    return pd.DataFrame(
        [
            {
                "restaurant_id": "b1",
                "name": "Jalsa",
                "address": "Banashankari, Bangalore",
                "city_normalized": "Bangalore",
                "location": "Banashankari",
                "cost_for_two": 800,
                "rate": 4.1,
                "votes": 775,
                "cuisines": "North Indian",
                "dish_liked": "Pasta, Dum Biryani, Masala Papad",
                "rest_type": "Casual Dining",
                "online_order": True,
                "book_table": True,
                "url": "http://example.com/1",
            },
            {
                "restaurant_id": "b2",
                "name": "Budget Bites",
                "address": "MG Road, Bangalore",
                "city_normalized": "Bangalore",
                "location": "MG Road",
                "cost_for_two": 300,
                "rate": None,
                "votes": 50,
                "cuisines": "South Indian",
                "dish_liked": "Thali",
                "rest_type": "Quick Bites",
                "online_order": True,
                "book_table": False,
                "url": "http://example.com/2",
            },
            {
                "restaurant_id": "b3",
                "name": "Premium Palace",
                "address": "Indiranagar, Bangalore",
                "city_normalized": "Bangalore",
                "location": "Indiranagar",
                "cost_for_two": 1500,
                "rate": 4.8,
                "votes": 2000,
                "cuisines": "Fine Dining",
                "dish_liked": "Steak",
                "rest_type": "Fine Dining",
                "online_order": True,
                "book_table": True,
                "url": "http://example.com/3",
            },
            {
                "restaurant_id": "m1",
                "name": "Sea View Cafe",
                "address": "Bandra, Mumbai",
                "city_normalized": "Mumbai",
                "location": "Bandra",
                "cost_for_two": 600,
                "rate": 4.5,
                "votes": 1200,
                "cuisines": "Cafe",
                "dish_liked": "Coffee",
                "rest_type": "Cafe",
                "online_order": False,
                "book_table": False,
                "url": "http://example.com/4",
            },
        ]
    )


@pytest.fixture
def bangalore_request() -> RecommendationRequest:
    return RecommendationRequest(city="Bangalore", max_price=800)
