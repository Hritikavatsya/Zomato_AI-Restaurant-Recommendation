"""Tests for Phase 4 CLI."""

import json

from phase4_recommendation.cli import run


class TestCli:
    def test_recommend_fallback_only(self, sample_parquet, capsys):
        code = run(
            [
                "--data-path",
                str(sample_parquet),
                "--fallback-only",
                "recommend",
                "--city",
                "Bangalore",
                "--max-price",
                "800",
                "--json",
            ]
        )
        assert code == 0
        data = json.loads(capsys.readouterr().out.strip())
        assert data["total"] >= 1
        assert data["source"] == "fallback"

    def test_recommend_invalid_city(self, sample_parquet, capsys):
        code = run(
            [
                "--data-path",
                str(sample_parquet),
                "--fallback-only",
                "recommend",
                "--city",
                "Delhi",
                "--max-price",
                "800",
                "--json",
            ]
        )
        assert code == 1
