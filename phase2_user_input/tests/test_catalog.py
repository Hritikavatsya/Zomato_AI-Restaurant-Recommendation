"""Tests for Phase 2 city catalog."""

import pandas as pd
import pytest

from phase2_user_input.catalog import CityCatalog, load_catalog


class TestCityCatalog:
    def test_from_dataframe_builds_cities(self, sample_catalog: CityCatalog):
        assert sample_catalog.cities == ["Bangalore", "Mumbai"]

    def test_resolve_city_case_insensitive(self, sample_catalog: CityCatalog):
        assert sample_catalog.resolve_city("bangalore") == "Bangalore"
        assert sample_catalog.resolve_city("MUMBAI") == "Mumbai"

    def test_resolve_unknown_city(self, sample_catalog: CityCatalog):
        assert sample_catalog.resolve_city("Delhi") is None
        assert sample_catalog.resolve_city("") is None

    def test_city_stats(self, sample_catalog: CityCatalog):
        stats = sample_catalog.get_stats("Bangalore")
        assert stats is not None
        assert stats.restaurant_count == 2
        assert stats.min_cost == 300
        assert stats.max_cost == 800

    def test_empty_dataframe(self):
        catalog = CityCatalog.from_dataframe(pd.DataFrame())
        assert catalog.cities == []


class TestLoadCatalog:
    def test_load_from_parquet(self, catalog_parquet_path):
        catalog = load_catalog(catalog_parquet_path)
        assert "Bangalore" in catalog.cities

    def test_missing_parquet_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError, match="Processed restaurant data not found"):
            load_catalog(tmp_path / "missing.parquet")
