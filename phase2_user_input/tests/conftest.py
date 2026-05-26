"""Fixtures for Phase 2 tests."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from phase2_user_input.catalog import CityCatalog


@pytest.fixture
def sample_catalog_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "restaurant_id": "a1",
                "name": "Jalsa",
                "address": "Banashankari, Bangalore",
                "city_normalized": "Bangalore",
                "location": "Banashankari",
                "cost_for_two": 800,
                "rate": 4.1,
                "votes": 775,
                "cuisines": "North Indian",
                "dish_liked": "Biryani",
                "rest_type": "Casual Dining",
                "online_order": True,
                "book_table": True,
                "url": "http://example.com/jalsa",
            },
            {
                "restaurant_id": "a2",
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
                "url": "http://example.com/budget",
            },
            {
                "restaurant_id": "m1",
                "name": "Sea View Cafe",
                "address": "Bandra, Mumbai",
                "city_normalized": "Mumbai",
                "location": "Bandra",
                "cost_for_two": 1200,
                "rate": 4.5,
                "votes": 1200,
                "cuisines": "Cafe",
                "dish_liked": "Coffee",
                "rest_type": "Cafe",
                "online_order": False,
                "book_table": False,
                "url": "http://example.com/cafe",
            },
        ]
    )


@pytest.fixture
def sample_catalog(sample_catalog_df: pd.DataFrame) -> CityCatalog:
    return CityCatalog.from_dataframe(sample_catalog_df)


@pytest.fixture
def catalog_parquet_path(sample_catalog_df: pd.DataFrame, tmp_path: Path) -> Path:
    path = tmp_path / "restaurants.parquet"
    sample_catalog_df.to_parquet(path, index=False)
    return path
