"""Tests for Phase 3 CLI."""

import json
from pathlib import Path

import pandas as pd
import pytest

from phase3_integrate.cli import run


@pytest.fixture
def phase3_parquet(tmp_path: Path, sample_restaurants_df: pd.DataFrame) -> Path:
    path = tmp_path / "restaurants.parquet"
    sample_restaurants_df.to_parquet(path, index=False)
    return path


class TestIntegrateCli:
    def test_integrate_json(self, phase3_parquet, capsys):
        code = run(
            [
                "--data-path",
                str(phase3_parquet),
                "integrate",
                "--city",
                "Bangalore",
                "--max-price",
                "800",
                "--skip-validation",
                "--json",
            ]
        )
        assert code == 0
        data = json.loads(capsys.readouterr().out.strip())
        assert data["total_matched"] == 2
        assert data["candidate_count"] == 2

    def test_integrate_request_json(self, phase3_parquet, capsys):
        code = run(
            [
                "--data-path",
                str(phase3_parquet),
                "integrate",
                "--request-json",
                '{"city":"Mumbai","max_price":700}',
                "--json",
            ]
        )
        assert code == 0
        data = json.loads(capsys.readouterr().out.strip())
        assert data["candidate_count"] == 1

    def test_empty_exits_two(self, phase3_parquet, capsys):
        code = run(
            [
                "--data-path",
                str(phase3_parquet),
                "integrate",
                "--city",
                "Bangalore",
                "--max-price",
                "50",
                "--skip-validation",
                "--json",
            ]
        )
        assert code == 2
        data = json.loads(capsys.readouterr().out.strip())
        assert data["candidate_count"] == 0

    def test_with_phase2_validation(self, phase3_parquet, capsys):
        code = run(
            [
                "--data-path",
                str(phase3_parquet),
                "integrate",
                "--city",
                "bangalore",
                "--max-price",
                "800",
                "--json",
            ]
        )
        assert code == 0
