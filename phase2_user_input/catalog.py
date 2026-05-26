"""Load city catalog and price stats from Phase 1 processed data."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd

from phase1_data_input.ingest import DEFAULT_PROCESSED_DIR, load_processed
from phase1_data_input.schema import DEFAULT_PARQUET_NAME
from phase2_user_input.schema import ValidationMessages


@dataclass(frozen=True)
class CityStats:
    """Restaurant count and cost range for a city in the catalog."""

    city: str
    restaurant_count: int
    min_cost: int
    max_cost: int
    median_cost: float


@dataclass
class CityCatalog:
    """Lookup of valid cities from processed parquet."""

    cities: list[str]
    stats_by_city: dict[str, CityStats]
    _lookup: dict[str, str]

    def resolve_city(self, user_city: str) -> Optional[str]:
        """Return canonical city name (case-insensitive) or None."""
        key = " ".join(user_city.strip().split()).lower()
        if not key:
            return None
        return self._lookup.get(key)

    def get_stats(self, canonical_city: str) -> Optional[CityStats]:
        return self.stats_by_city.get(canonical_city)

    @classmethod
    def from_dataframe(cls, df: pd.DataFrame) -> "CityCatalog":
        if df.empty or "city_normalized" not in df.columns:
            return cls(cities=[], stats_by_city={}, _lookup={})

        grouped = df.groupby("city_normalized", dropna=True)
        stats_by_city: dict[str, CityStats] = {}
        lookup: dict[str, str] = {}

        for city, group in grouped:
            canonical = str(city).strip()
            if not canonical:
                continue
            costs = group["cost_for_two"].dropna().astype(int)
            if costs.empty:
                continue
            stats_by_city[canonical] = CityStats(
                city=canonical,
                restaurant_count=len(group),
                min_cost=int(costs.min()),
                max_cost=int(costs.max()),
                median_cost=float(costs.median()),
            )
            lookup[canonical.lower()] = canonical

        cities = sorted(stats_by_city.keys())
        return cls(cities=cities, stats_by_city=stats_by_city, _lookup=lookup)


def default_parquet_path() -> Path:
    return DEFAULT_PROCESSED_DIR / DEFAULT_PARQUET_NAME


def load_catalog(parquet_path: Optional[Path] = None) -> CityCatalog:
    """Build catalog from Phase 1 processed restaurants parquet."""
    path = parquet_path or default_parquet_path()
    if not path.exists():
        raise FileNotFoundError(
            ValidationMessages.CATALOG_MISSING.format(path=path.resolve())
        )
    df = load_processed(path)
    return CityCatalog.from_dataframe(df)
