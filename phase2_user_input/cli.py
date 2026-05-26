"""CLI commands for Phase 2 user input."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from phase2_user_input.catalog import default_parquet_path, load_catalog
from phase2_user_input.schema import RecommendationRequest, ValidationResult
from phase2_user_input.validators import validate_user_input


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Phase 2: Capture and validate city + max price for Zomato recommendations.",
    )
    parser.add_argument(
        "--data-path",
        type=Path,
        default=None,
        help="Path to Phase 1 restaurants.parquet (default: phase1 processed output)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    list_cmd = sub.add_parser(
        "list-cities",
        help="List cities available in the processed catalog",
    )
    list_cmd.add_argument(
        "--json",
        action="store_true",
        help="Output cities as JSON array",
    )
    list_cmd.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Max cities to show in table mode (0 = all)",
    )

    rec = sub.add_parser(
        "recommend",
        help="Validate city and max price; output request JSON for Phase 3",
    )
    rec.add_argument("--city", type=str, default=None, help="City name")
    rec.add_argument(
        "--max-price",
        type=str,
        default=None,
        dest="max_price",
        help="Maximum budget in INR for two people",
    )
    rec.add_argument(
        "--interactive",
        action="store_true",
        help="Prompt for city and price when flags are omitted",
    )
    rec.add_argument(
        "--json",
        action="store_true",
        help="Print only JSON request on success (no extra messages)",
    )

    return parser


def prompt_user_input() -> tuple[str, str]:
    city = input("Enter city: ").strip()
    max_price = input("Max budget (INR for two people): ").strip()
    return city, max_price


def format_validation_output(result: ValidationResult, as_json: bool) -> str:
    if result.ok and result.request is not None:
        if as_json:
            return json.dumps(result.request.to_dict())
        lines = [
            "Input validated successfully.",
            f"  City: {result.request.city}",
            f"  Max price (for two): INR {result.request.max_price}",
        ]
        for warning in result.warnings:
            lines.append(f"  Warning: {warning}")
        lines.append(json.dumps(result.request.to_dict()))
        return "\n".join(lines)

    lines = ["Validation failed:"]
    lines.extend(f"  - {err}" for err in result.errors)
    for warning in result.warnings:
        lines.append(f"  Warning: {warning}")
    return "\n".join(lines)


def cmd_list_cities(args: argparse.Namespace) -> int:
    try:
        catalog = load_catalog(args.data_path)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(catalog.cities))
        return 0

    limit = args.limit if args.limit > 0 else len(catalog.cities)
    print(f"Cities in catalog ({len(catalog.cities)} total):\n")
    print(f"{'City':<40} {'Count':>8} {'Min INR':>8} {'Max INR':>8}")
    print("-" * 68)
    for city in catalog.cities[:limit]:
        stats = catalog.stats_by_city[city]
        print(
            f"{city:<40} {stats.restaurant_count:>8} "
            f"{stats.min_cost:>8} {stats.max_cost:>8}"
        )
    if limit < len(catalog.cities):
        print(f"\n... and {len(catalog.cities) - limit} more. Use --limit 0 to show all.")
    return 0


def cmd_recommend(args: argparse.Namespace) -> int:
    try:
        catalog = load_catalog(args.data_path)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    city = args.city
    max_price = args.max_price

    if args.interactive or (city is None and max_price is None):
        city, max_price = prompt_user_input()
    elif city is None or max_price is None:
        print(
            "Provide both --city and --max-price, or use --interactive.",
            file=sys.stderr,
        )
        return 1

    result = validate_user_input(city, max_price, catalog)
    output = format_validation_output(result, as_json=args.json)
    print(output, file=sys.stderr if not result.ok else sys.stdout)

    if not result.ok:
        return 1
    return 0


def run(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "list-cities":
        return cmd_list_cities(args)
    if args.command == "recommend":
        return cmd_recommend(args)
    parser.print_help()
    return 1


def get_validated_request(
    city: str,
    max_price: object,
    parquet_path: Optional[Path] = None,
) -> RecommendationRequest:
    """
    Programmatic API for later phases.

    Raises ValueError if validation fails.
    """
    catalog = load_catalog(parquet_path)
    result = validate_user_input(city, max_price, catalog)
    if not result.ok or result.request is None:
        raise ValueError("; ".join(result.errors))
    return result.request
