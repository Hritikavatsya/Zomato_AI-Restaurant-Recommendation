"""CLI for Phase 3 integration."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from phase2_user_input.catalog import load_catalog
from phase2_user_input.schema import RecommendationRequest
from phase2_user_input.validators import validate_user_input
from phase3_integrate.candidate_builder import get_candidates, integrate_request


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Phase 3: Filter restaurants and build candidate set for Groq ranking.",
    )
    parser.add_argument(
        "--data-path",
        type=Path,
        default=None,
        help="Path to Phase 1 restaurants.parquet",
    )
    parser.add_argument(
        "--max-candidates",
        type=int,
        default=80,
        help="Max candidates sent to LLM after pre-truncation",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    integrate_cmd = sub.add_parser(
        "integrate",
        help="Filter catalog by city and max price; output candidate JSON",
    )
    integrate_cmd.add_argument("--city", type=str, default=None)
    integrate_cmd.add_argument("--max-price", type=str, default=None, dest="max_price")
    integrate_cmd.add_argument(
        "--min-price",
        type=int,
        default=0,
        help="Optional minimum cost for two",
    )
    integrate_cmd.add_argument(
        "--request-json",
        type=str,
        default=None,
        help='Phase 2 request JSON, e.g. {"city":"Bangalore","max_price":800}',
    )
    integrate_cmd.add_argument(
        "--json",
        action="store_true",
        help="Print only JSON result on stdout",
    )
    integrate_cmd.add_argument(
        "--skip-validation",
        action="store_true",
        help="Trust --city/--max-price without Phase 2 catalog check",
    )

    return parser


def _resolve_request(args: argparse.Namespace) -> RecommendationRequest:
    if args.request_json:
        data = json.loads(args.request_json)
        return RecommendationRequest(
            city=str(data["city"]),
            max_price=int(data["max_price"]),
        )

    if args.skip_validation:
        if not args.city or args.max_price is None:
            raise ValueError("Provide --city and --max-price, or --request-json.")
        from phase2_user_input.validators import parse_max_price

        price = parse_max_price(args.max_price)
        if price is None:
            raise ValueError("Invalid --max-price.")
        return RecommendationRequest(city=args.city.strip(), max_price=price)

    catalog = load_catalog(args.data_path)
    result = validate_user_input(args.city, args.max_price, catalog)
    if not result.ok or result.request is None:
        raise ValueError("; ".join(result.errors))
    for warning in result.warnings:
        print(f"Warning: {warning}", file=sys.stderr)
    return result.request


def cmd_integrate(args: argparse.Namespace) -> int:
    try:
        request = _resolve_request(args)
    except (ValueError, json.JSONDecodeError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    try:
        result = integrate_request(
            request,
            parquet_path=args.data_path,
            max_candidates=args.max_candidates,
            min_price=args.min_price,
        )
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result.to_dict()))
    else:
        print(f"City: {result.request.city}")
        print(f"Max price (for two): INR {result.request.max_price}")
        print(f"Total matched: {result.total_matched}")
        print(f"Candidates for LLM: {len(result.candidates)}")
        print(f"Truncated: {result.truncated}")
        print(f"Filter time: {result.filter_time_ms:.2f} ms")
        if result.message:
            print(f"Message: {result.message}")
        else:
            print("Top candidates (id, name, cost, rate):")
            for c in result.candidates[:5]:
                print(
                    f"  - {c.id} | {c.name} | INR {c.cost_for_two} | rate={c.rate}"
                )
            if len(result.candidates) > 5:
                print(f"  ... and {len(result.candidates) - 5} more")
        print(json.dumps(result.to_dict()))

    return 0 if not result.is_empty else 2


def run(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "integrate":
        return cmd_integrate(args)
    parser.print_help()
    return 1
