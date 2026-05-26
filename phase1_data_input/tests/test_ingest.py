"""Tests for Phase 1 ingestion pipeline."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from phase1_data_input.ingest import (
    build_quality_report,
    load_processed,
    run_ingestion,
    save_processed,
    transform_dataframe,
)
from phase1_data_input.schema import PROCESSED_COLUMNS


class TestTransformDataframe:
    def test_output_columns(self, sample_raw_df: pd.DataFrame):
        result = transform_dataframe(sample_raw_df)
        assert list(result.columns) == PROCESSED_COLUMNS

    def test_deduplicates_by_name_and_address(self, sample_raw_df: pd.DataFrame):
        result = transform_dataframe(sample_raw_df)
        jalsa = result[result["name"] == "Jalsa"]
        assert len(jalsa) == 1

    def test_drops_rows_missing_required_fields(self, sample_raw_df: pd.DataFrame):
        result = transform_dataframe(sample_raw_df)
        assert "No Address Place" not in result["name"].values

    def test_parses_cost_and_city(self, sample_raw_df: pd.DataFrame):
        result = transform_dataframe(sample_raw_df)
        jalsa = result.loc[result["name"] == "Jalsa"].iloc[0]
        assert jalsa["cost_for_two"] == 800
        assert jalsa["city_normalized"] == "Bangalore"
        assert jalsa["rate"] == 4.1
        assert jalsa["votes"] == 775
        assert jalsa["online_order"] == True  # noqa: E712

    def test_bengaluru_normalized_to_bangalore(self, sample_raw_df: pd.DataFrame):
        result = transform_dataframe(sample_raw_df)
        budget = result.loc[result["name"] == "Budget Bites"].iloc[0]
        assert budget["city_normalized"] == "Bangalore"
        assert budget["cost_for_two"] == 300

    def test_restaurant_id_is_stable(self, sample_raw_df: pd.DataFrame):
        first = transform_dataframe(sample_raw_df)
        second = transform_dataframe(sample_raw_df)
        assert first["restaurant_id"].tolist() == second["restaurant_id"].tolist()

    def test_mumbai_row_preserved(self, sample_raw_df: pd.DataFrame):
        result = transform_dataframe(sample_raw_df)
        assert "Sea View Cafe" in result["name"].values
        cafe = result.loc[result["name"] == "Sea View Cafe"].iloc[0]
        assert cafe["city_normalized"] == "Mumbai"
        assert cafe["cost_for_two"] == 1200


class TestQualityReport:
    def test_report_fields(self, sample_raw_df: pd.DataFrame):
        processed = transform_dataframe(sample_raw_df)
        report = build_quality_report(sample_raw_df, processed)
        assert report["raw_row_count"] == len(sample_raw_df)
        assert report["processed_row_count"] == len(processed)
        assert report["valid_city_normalized_pct"] == 100.0
        assert report["valid_cost_for_two_pct"] == 100.0
        assert report["meets_exit_criteria"] == True  # noqa: E712
        assert report["city_count"] >= 2

    def test_missing_rating_pct(self, sample_raw_df: pd.DataFrame):
        processed = transform_dataframe(sample_raw_df)
        report = build_quality_report(sample_raw_df, processed)
        assert report["missing_rating_pct"] > 0


class TestSaveAndLoad:
    def test_save_processed_writes_parquet_and_report(
        self, sample_raw_df: pd.DataFrame, tmp_output_dir
    ):
        processed = transform_dataframe(sample_raw_df)
        report = build_quality_report(sample_raw_df, processed)
        parquet_path, report_path = save_processed(
            processed, tmp_output_dir, report=report
        )

        assert parquet_path.exists()
        assert report_path.exists()

        loaded = pd.read_parquet(parquet_path)
        assert len(loaded) == len(processed)

        saved_report = json.loads(report_path.read_text(encoding="utf-8"))
        assert saved_report["row_count"] == len(processed)

    def test_load_processed_roundtrip(
        self, sample_raw_df: pd.DataFrame, tmp_output_dir
    ):
        processed = transform_dataframe(sample_raw_df)
        save_processed(processed, tmp_output_dir)
        path = tmp_output_dir / "restaurants.parquet"
        loaded = load_processed(path)
        assert len(loaded) == len(processed)


class TestRunIngestion:
    def test_run_ingestion_with_in_memory_raw(
        self, sample_raw_df: pd.DataFrame, tmp_output_dir
    ):
        processed, report, parquet_path, report_path = run_ingestion(
            output_dir=tmp_output_dir,
            raw_df=sample_raw_df,
        )
        assert len(processed) == 3
        assert parquet_path.exists()
        assert report_path.exists()
        assert report["meets_exit_criteria"] == True  # noqa: E712

    def test_processed_parquet_loads_under_five_seconds(
        self, sample_raw_df: pd.DataFrame, tmp_output_dir
    ):
        import time

        run_ingestion(output_dir=tmp_output_dir, raw_df=sample_raw_df)
        start = time.perf_counter()
        df = load_processed(tmp_output_dir / "restaurants.parquet")
        elapsed = time.perf_counter() - start
        assert len(df) >= 1
        assert elapsed < 5.0


@pytest.mark.integration
class TestHuggingFaceLoad:
    """Optional live test against Hugging Face (skipped by default)."""

    @pytest.mark.skip(reason="Downloads ~574MB dataset; run with: pytest -m integration")
    def test_load_raw_from_huggingface(self):
        from phase1_data_input.ingest import load_raw_from_huggingface

        df = load_raw_from_huggingface()
        assert len(df) > 50_000
        assert "name" in df.columns
        assert "approx_cost(for two people)" in df.columns
