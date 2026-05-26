"""Tests for Phase 2 CLI."""

import json
from io import StringIO
from unittest.mock import patch

import pytest

from phase2_user_input.cli import (
    cmd_list_cities,
    cmd_recommend,
    get_validated_request,
    run,
)


class TestListCitiesCommand:
    def test_list_cities_table(self, catalog_parquet_path, capsys):
        args = type("Args", (), {"data_path": catalog_parquet_path, "json": False, "limit": 10})()
        assert cmd_list_cities(args) == 0
        out = capsys.readouterr().out
        assert "Bangalore" in out
        assert "Mumbai" in out

    def test_list_cities_json(self, catalog_parquet_path, capsys):
        args = type("Args", (), {"data_path": catalog_parquet_path, "json": True, "limit": 10})()
        assert cmd_list_cities(args) == 0
        cities = json.loads(capsys.readouterr().out.strip())
        assert "Bangalore" in cities


class TestRecommendCommand:
    def test_recommend_success_json(self, catalog_parquet_path, capsys):
        args = type(
            "Args",
            (),
            {
                "data_path": catalog_parquet_path,
                "city": "Bangalore",
                "max_price": "800",
                "interactive": False,
                "json": True,
            },
        )()
        assert cmd_recommend(args) == 0
        payload = json.loads(capsys.readouterr().out.strip())
        assert payload == {"city": "Bangalore", "max_price": 800}

    def test_recommend_invalid_city_exits_one(self, catalog_parquet_path, capsys):
        args = type(
            "Args",
            (),
            {
                "data_path": catalog_parquet_path,
                "city": "Delhi",
                "max_price": "800",
                "interactive": False,
                "json": False,
            },
        )()
        assert cmd_recommend(args) == 1
        err = capsys.readouterr().err
        assert "Validation failed" in err

    def test_recommend_missing_args(self, catalog_parquet_path, capsys):
        args = type(
            "Args",
            (),
            {
                "data_path": catalog_parquet_path,
                "city": "Bangalore",
                "max_price": None,
                "interactive": False,
                "json": False,
            },
        )()
        assert cmd_recommend(args) == 1


class TestRunMain:
    def test_run_list_cities(self, catalog_parquet_path):
        assert (
            run(
                [
                    "--data-path",
                    str(catalog_parquet_path),
                    "list-cities",
                    "--json",
                ]
            )
            == 0
        )

    def test_run_recommend(self, catalog_parquet_path):
        assert (
            run(
                [
                    "--data-path",
                    str(catalog_parquet_path),
                    "recommend",
                    "--city",
                    "Mumbai",
                    "--max-price",
                    "1500",
                    "--json",
                ]
            )
            == 0
        )


class TestGetValidatedRequest:
    def test_programmatic_api(self, catalog_parquet_path):
        req = get_validated_request("bangalore", 600, catalog_parquet_path)
        assert req.city == "Bangalore"
        assert req.max_price == 600

    def test_raises_on_invalid(self, catalog_parquet_path):
        with pytest.raises(ValueError, match="No restaurants found"):
            get_validated_request("Paris", 500, catalog_parquet_path)


class TestInteractivePrompt:
    def test_interactive_prompt(self, catalog_parquet_path, capsys):
        args = type(
            "Args",
            (),
            {
                "data_path": catalog_parquet_path,
                "city": None,
                "max_price": None,
                "interactive": True,
                "json": True,
            },
        )()
        with patch(
            "phase2_user_input.cli.prompt_user_input",
            return_value=("mumbai", "2000"),
        ):
            assert cmd_recommend(args) == 0
        payload = json.loads(capsys.readouterr().out.strip())
        assert payload["city"] == "Mumbai"
