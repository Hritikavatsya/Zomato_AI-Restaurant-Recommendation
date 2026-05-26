"""Pure functions for parsing and normalizing raw Zomato fields."""

from __future__ import annotations

import re
from typing import Optional

RATE_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*/\s*5", re.IGNORECASE)
DIGITS_PATTERN = re.compile(r"\d+")

KNOWN_METROS = (
    "Bangalore",
    "Bengaluru",
    "Mumbai",
    "Delhi",
    "New Delhi",
    "Gurgaon",
    "Gurugram",
    "Noida",
    "Hyderabad",
    "Chennai",
    "Kolkata",
    "Pune",
    "Ahmedabad",
    "Jaipur",
    "Lucknow",
    "Chandigarh",
    "Indore",
    "Goa",
    "Kochi",
    "Coimbatore",
)


def parse_rate(value: object) -> Optional[float]:
    """Parse rating strings like '4.1/5' into a float; None if missing/invalid."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.upper() in {"NEW", "NA", "N/A", "-", "NONE"}:
        return None
    match = RATE_PATTERN.search(text)
    if match:
        return float(match.group(1))
    try:
        rating = float(text)
        if 0 <= rating <= 5:
            return rating
    except ValueError:
        return None
    return None


def parse_cost(value: object) -> Optional[int]:
    """Extract integer INR cost from strings like '800' or '1,200 for two'."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.upper() in {"NA", "N/A", "-", "NONE"}:
        return None
    digits = DIGITS_PATTERN.findall(text.replace(",", ""))
    if not digits:
        return None
    cost = int("".join(digits))
    return cost if cost > 0 else None


def parse_votes(value: object) -> Optional[int]:
    """Parse vote counts from string values."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.upper() in {"NA", "N/A", "-", "NONE"}:
        return None
    digits = DIGITS_PATTERN.findall(text.replace(",", ""))
    if not digits:
        return None
    votes = int("".join(digits))
    return votes if votes >= 0 else None


def normalize_city(city: str) -> str:
    """Normalize city name to title case with known aliases."""
    cleaned = " ".join(city.strip().split())
    aliases = {
        "bengaluru": "Bangalore",
        "bangalore": "Bangalore",
        "gurugram": "Gurgaon",
        "new delhi": "New Delhi",
    }
    key = cleaned.lower()
    if key in aliases:
        return aliases[key]
    return cleaned.title()


def extract_city_from_address(address: object) -> Optional[str]:
    """
    Derive city from address: prefer known metro names, else last comma segment.
    """
    if address is None:
        return None
    text = str(address).strip()
    if not text:
        return None

    lower_text = text.lower()
    for metro in sorted(KNOWN_METROS, key=len, reverse=True):
        if metro.lower() in lower_text:
            return normalize_city(metro)

    parts = [part.strip() for part in text.split(",") if part.strip()]
    if parts:
        candidate = parts[-1]
        if candidate.isdigit() and len(parts) >= 2:
            candidate = parts[-2]
        if candidate and not candidate.isdigit() and len(candidate) > 1:
            return normalize_city(candidate)

    return None


def yes_no_to_bool(value: object) -> Optional[bool]:
    """Convert Yes/No style fields to booleans."""
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in {"yes", "true", "1"}:
        return True
    if text in {"no", "false", "0"}:
        return False
    return None
