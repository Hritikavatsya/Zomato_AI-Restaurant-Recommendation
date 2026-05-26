"""Shared pytest fixtures for Phase 1."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_raw_df() -> pd.DataFrame:
    """Minimal raw rows matching the Hugging Face schema."""
    return pd.DataFrame(
        [
            {
                "url": "https://www.zomato.com/bangalore/jalsa",
                "address": "942, 21st Main Road, 2nd Stage, Banashankari, Bangalore",
                "name": "Jalsa",
                "online_order": "Yes",
                "book_table": "Yes",
                "rate": "4.1/5",
                "votes": "775",
                "phone": "080 42297555",
                "location": "Banashankari",
                "rest_type": "Casual Dining",
                "dish_liked": "Pasta, Dum Biryani",
                "cuisines": "North Indian, Mughlai, Chinese",
                "approx_cost(for two people)": "800",
                "reviews_list": "[]",
                "menu_item": "[]",
                "listed_in(type)": "Buffet",
                "listed_in(city)": "Banashankari",
            },
            {
                "url": "https://www.zomato.com/mumbai/cafe",
                "address": "Linking Road, Bandra West, Mumbai",
                "name": "Sea View Cafe",
                "online_order": "No",
                "book_table": "No",
                "rate": "4.5/5",
                "votes": "1,200",
                "phone": "",
                "location": "Bandra",
                "rest_type": "Cafe",
                "dish_liked": "Coffee",
                "cuisines": "Cafe, Italian",
                "approx_cost(for two people)": "1,200",
                "reviews_list": "[]",
                "menu_item": "[]",
                "listed_in(type)": "Cafes",
                "listed_in(city)": "Bandra",
            },
            {
                "url": "https://www.zomato.com/bangalore/jalsa-dup",
                "address": "942, 21st Main Road, 2nd Stage, Banashankari, Bangalore",
                "name": "Jalsa",
                "online_order": "Yes",
                "book_table": "Yes",
                "rate": "4.1/5",
                "votes": "775",
                "phone": "",
                "location": "Banashankari",
                "rest_type": "Casual Dining",
                "dish_liked": "Pasta",
                "cuisines": "North Indian",
                "approx_cost(for two people)": "800",
                "reviews_list": "[]",
                "menu_item": "[]",
                "listed_in(type)": "Buffet",
                "listed_in(city)": "Banashankari",
            },
            {
                "url": "https://www.zomato.com/invalid",
                "address": "",
                "name": "No Address Place",
                "online_order": "No",
                "book_table": "No",
                "rate": "NEW",
                "votes": "",
                "phone": "",
                "location": "Unknown",
                "rest_type": "Casual Dining",
                "dish_liked": "",
                "cuisines": "Indian",
                "approx_cost(for two people)": "",
                "reviews_list": "[]",
                "menu_item": "[]",
                "listed_in(type)": "",
                "listed_in(city)": "",
            },
            {
                "url": "https://www.zomato.com/bangalore/budget",
                "address": "MG Road, Bengaluru",
                "name": "Budget Bites",
                "online_order": "Yes",
                "book_table": "No",
                "rate": "-",
                "votes": "50",
                "phone": "",
                "location": "MG Road",
                "rest_type": "Quick Bites",
                "dish_liked": "Thali",
                "cuisines": "South Indian",
                "approx_cost(for two people)": "300",
                "reviews_list": "[]",
                "menu_item": "[]",
                "listed_in(type)": "",
                "listed_in(city)": "MG Road",
            },
        ]
    )


@pytest.fixture
def tmp_output_dir(tmp_path: Path) -> Path:
    return tmp_path / "processed"
