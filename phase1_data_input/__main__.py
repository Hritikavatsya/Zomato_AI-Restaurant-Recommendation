"""CLI entry: python -m phase1_data_input"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from phase1_data_input.ingest import DEFAULT_PROCESSED_DIR, run_ingestion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phase 1: Ingest and normalize Zomato restaurant data from Hugging Face."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_PROCESSED_DIR,
        help="Directory for processed parquet and quality report",
    )
    parser.add_argument(
        "--dataset-id",
        default="ManikaSaini/zomato-restaurant-recommendation",
        help="Hugging Face dataset identifier",
    )
    args = parser.parse_args(argv)

    print(f"Loading dataset: {args.dataset_id}")
    print(f"Output directory: {args.output_dir.resolve()}")

    try:
        processed, report, parquet_path, report_path = run_ingestion(
            output_dir=args.output_dir,
            dataset_id=args.dataset_id,
        )
    except Exception as exc:
        print(f"Ingestion failed: {exc}", file=sys.stderr)
        return 1

    print(f"Processed rows: {len(processed)}")
    print(f"Parquet saved: {parquet_path}")
    print(f"Quality report: {report_path}")
    print(f"Valid city %: {report['valid_city_normalized_pct']}")
    print(f"Valid cost %: {report['valid_cost_for_two_pct']}")
    print(f"Exit criteria met: {report['meets_exit_criteria']}")
    return 0 if report["meets_exit_criteria"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
