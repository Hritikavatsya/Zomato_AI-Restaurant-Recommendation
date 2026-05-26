"""CLI for Phase 4 Groq recommendations."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from phase4_recommendation.config import load_config
from phase4_recommendation.pipeline import run_recommendation_pipeline
from phase4_recommendation.groq_ranker import recommend_with_groq
from phase3_integrate.candidate_builder import integrate_request
from phase2_user_input.catalog import load_catalog
from phase2_user_input.validators import validate_user_input


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Phase 4: Rank restaurants with Groq LLM.",
    )
    parser.add_argument(
        "--data-path",
        type=Path,
        default=None,
        help="Path to Phase 1 restaurants.parquet",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to config.yaml",
    )
    parser.add_argument(
        "--fallback-only",
        action="store_true",
        help="Skip Groq API; use deterministic fallback ranker",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    rec = sub.add_parser("recommend", help="Full pipeline: validate → integrate → Groq rank")
    rec.add_argument("--city", type=str, required=True)
    rec.add_argument("--max-price", type=str, required=True, dest="max_price")
    rec.add_argument("--top-k", type=int, default=None)
    rec.add_argument("--json", action="store_true", help="Print JSON only")

    return parser


def cmd_recommend(args: argparse.Namespace) -> int:
    config = load_config(args.config)

    try:
        if args.fallback_only:
            catalog = load_catalog(args.data_path)
            validation = validate_user_input(args.city, args.max_price, catalog)
            if not validation.ok or validation.request is None:
                print("Validation failed:", file=sys.stderr)
                for err in validation.errors:
                    print(f"  - {err}", file=sys.stderr)
                return 1
            integration = integrate_request(
                validation.request,
                parquet_path=args.data_path,
                max_candidates=config.max_candidates_for_llm,
            )
            if integration.is_empty:
                print(integration.message, file=sys.stderr)
                return 2
            result = recommend_with_groq(
                integration.candidates,
                city=validation.request.city,
                max_price=validation.request.max_price,
                top_k=args.top_k,
                config=config,
                use_fallback_only=True,
            )
        else:
            result = run_recommendation_pipeline(
                args.city,
                args.max_price,
                parquet_path=args.data_path,
                config=config,
            )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result.to_dict()))
    else:
        print(f"City: {result.city} | Budget: INR {result.max_price}")
        print(f"Source: {result.source} | Model: {result.model}")
        print(f"Recommendations: {result.total} | Latency: {result.latency_ms:.0f} ms")
        if result.message:
            print(f"Note: {result.message}")
        for r in result.restaurants:
            rating = f"{r.rating}" if r.rating is not None else "N/A"
            print(
                f"  #{r.rank} {r.name} | INR {r.cost_for_two} | "
                f"rating={rating} | {r.location}"
            )
            print(f"       {r.reason}")
        print(json.dumps(result.to_dict()))

    if result.total == 0:
        return 2
    return 0


def run(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "recommend":
        return cmd_recommend(args)
    parser.print_help()
    return 1
