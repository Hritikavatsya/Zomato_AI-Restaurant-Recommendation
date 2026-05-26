"""Shared fixtures for Phase 4 tests."""

from __future__ import annotations

import json
import os

import pandas as pd
import pytest

from phase3_integrate.schema import CandidatePayload


@pytest.fixture
def sample_candidates() -> list[CandidatePayload]:
    return [
        CandidatePayload(
            id="b1",
            name="Jalsa",
            rate=4.1,
            votes=775,
            cost_for_two=800,
            cuisines="North Indian, Mughlai",
            location="Banashankari",
            rest_type="Casual Dining",
            dish_liked="Pasta, Dum Biryani",
            online_order=True,
            book_table=True,
        ),
        CandidatePayload(
            id="b2",
            name="Budget Bites",
            rate=3.5,
            votes=50,
            cost_for_two=300,
            cuisines="South Indian",
            location="MG Road",
            rest_type="Quick Bites",
            dish_liked="Thali",
            online_order=True,
            book_table=False,
        ),
        CandidatePayload(
            id="b3",
            name="Premium Palace",
            rate=4.8,
            votes=2000,
            cost_for_two=750,
            cuisines="Fine Dining",
            location="Indiranagar",
            rest_type="Fine Dining",
            dish_liked="Steak",
            online_order=True,
            book_table=True,
        ),
    ]


@pytest.fixture
def groq_json_response(sample_candidates: list[CandidatePayload]) -> str:
    """Valid Groq-style JSON picking b3 and b1."""
    return json.dumps(
        {
            "recommendations": [
                {
                    "id": "b3",
                    "rank": 1,
                    "reason": "Top rated fine dining within budget.",
                },
                {
                    "id": "b1",
                    "rank": 2,
                    "reason": "Popular North Indian with strong reviews.",
                },
            ]
        }
    )


@pytest.fixture
def sample_parquet(tmp_path, sample_candidates):
    """Minimal parquet for pipeline CLI tests."""
    rows = []
    for c in sample_candidates:
        rows.append(
            {
                "restaurant_id": c.id,
                "name": c.name,
                "address": f"{c.location}, Bangalore",
                "city_normalized": "Bangalore",
                "location": c.location,
                "cost_for_two": c.cost_for_two,
                "rate": c.rate,
                "votes": c.votes,
                "cuisines": c.cuisines,
                "dish_liked": c.dish_liked,
                "rest_type": c.rest_type,
                "online_order": c.online_order,
                "book_table": c.book_table,
                "url": "http://example.com",
            }
        )
    path = tmp_path / "restaurants.parquet"
    pd.DataFrame(rows).to_parquet(path, index=False)
    return path


@pytest.fixture
def has_groq_api_key() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))
