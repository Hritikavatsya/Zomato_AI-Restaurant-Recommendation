"""Load, clean, and persist the Zomato restaurant dataset (Phase 1)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from phase1_data_input.schema import (
    DATASET_ID,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_PARQUET_NAME,
    DEFAULT_REPORT_NAME,
    PROCESSED_COLUMNS,
    RAW_COST_COLUMN,
)
from phase1_data_input.transformers import (
    extract_city_from_address,
    parse_cost,
    parse_rate,
    parse_votes,
    yes_no_to_bool,
)

PHASE1_ROOT = Path(__file__).resolve().parent
DEFAULT_PROCESSED_DIR = PHASE1_ROOT / DEFAULT_OUTPUT_DIR


def load_raw_from_huggingface(
    dataset_id: str = DATASET_ID,
    split: str = "train",
) -> pd.DataFrame:
    """Download and load the Hugging Face dataset as a pandas DataFrame."""
    from datasets import load_dataset

    dataset = load_dataset(dataset_id, split=split)
    return dataset.to_pandas()


def load_raw_from_parquet(path: Path) -> pd.DataFrame:
    """Load a previously saved raw or processed parquet file."""
    return pd.read_parquet(path)


def _build_restaurant_id(name: str, address: str) -> str:
    key = f"{name.strip().lower()}|{address.strip().lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def transform_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Apply normalization, deduplication, and required-field filtering."""
    working = df.copy()

    working["city_normalized"] = working["address"].map(extract_city_from_address)
    working["cost_for_two"] = working[RAW_COST_COLUMN].map(parse_cost)
    working["rate"] = working["rate"].map(parse_rate)
    working["votes"] = working["votes"].map(parse_votes)
    working["online_order"] = working["online_order"].map(yes_no_to_bool)
    working["book_table"] = working["book_table"].map(yes_no_to_bool)

    working["restaurant_id"] = working.apply(
        lambda row: _build_restaurant_id(
            str(row.get("name", "")),
            str(row.get("address", "")),
        ),
        axis=1,
    )

    processed = working.rename(
        columns={
            "name": "name",
            "address": "address",
            "location": "location",
            "cuisines": "cuisines",
            "dish_liked": "dish_liked",
            "rest_type": "rest_type",
            "url": "url",
        }
    )

    processed = processed[PROCESSED_COLUMNS].copy()
    processed = processed.drop_duplicates(subset=["name", "address"], keep="first")

    required_mask = (
        processed["name"].notna()
        & (processed["name"].astype(str).str.strip() != "")
        & processed["city_normalized"].notna()
        & (processed["city_normalized"].astype(str).str.strip() != "")
        & processed["cost_for_two"].notna()
    )
    processed = processed.loc[required_mask].reset_index(drop=True)
    return processed


def build_quality_report(
    raw_df: pd.DataFrame,
    processed_df: pd.DataFrame,
    dataset_id: str = DATASET_ID,
) -> dict[str, Any]:
    """Build a data quality summary for the ingestion run."""
    total_raw = len(raw_df)
    total_processed = len(processed_df)

    valid_city_pct = (
        100.0 * processed_df["city_normalized"].notna().sum() / total_processed
        if total_processed
        else 0.0
    )
    valid_cost_pct = (
        100.0 * processed_df["cost_for_two"].notna().sum() / total_processed
        if total_processed
        else 0.0
    )
    missing_rating_pct = (
        100.0 * processed_df["rate"].isna().sum() / total_processed
        if total_processed
        else 0.0
    )

    cities = sorted(processed_df["city_normalized"].dropna().unique().tolist())

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_id": dataset_id,
        "raw_row_count": total_raw,
        "processed_row_count": total_processed,
        "rows_dropped": total_raw - total_processed,
        "valid_city_normalized_pct": round(valid_city_pct, 2),
        "valid_cost_for_two_pct": round(valid_cost_pct, 2),
        "missing_rating_pct": round(missing_rating_pct, 2),
        "city_count": len(cities),
        "cities_sample": cities[:20],
        "cost_for_two_min": int(processed_df["cost_for_two"].min())
        if total_processed
        else None,
        "cost_for_two_max": int(processed_df["cost_for_two"].max())
        if total_processed
        else None,
        "cost_for_two_median": float(processed_df["cost_for_two"].median())
        if total_processed
        else None,
        "meets_exit_criteria": bool(
            valid_city_pct >= 95.0 and valid_cost_pct >= 95.0
        ),
    }


def save_processed(
    df: pd.DataFrame,
    output_dir: Path,
    parquet_name: str = DEFAULT_PARQUET_NAME,
    report_name: str = DEFAULT_REPORT_NAME,
    report: Optional[dict[str, Any]] = None,
) -> tuple[Path, Path]:
    """Write processed parquet and optional quality report JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = output_dir / parquet_name
    report_path = output_dir / report_name

    df.to_parquet(parquet_path, index=False, engine="pyarrow")

    if report is not None:
        report = {**report, "parquet_path": str(parquet_path), "row_count": len(df)}
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return parquet_path, report_path


def run_ingestion(
    output_dir: Optional[Path] = None,
    dataset_id: str = DATASET_ID,
    raw_df: Optional[pd.DataFrame] = None,
) -> tuple[pd.DataFrame, dict[str, Any], Path, Path]:
    """
    Full Phase 1 pipeline: load → transform → report → save.

    Pass `raw_df` in tests to skip Hugging Face download.
    """
    output_dir = output_dir or DEFAULT_PROCESSED_DIR
    raw = raw_df if raw_df is not None else load_raw_from_huggingface(dataset_id)
    processed = transform_dataframe(raw)
    report = build_quality_report(raw, processed, dataset_id=dataset_id)
    parquet_path, report_path = save_processed(
        processed, output_dir, report=report
    )
    return processed, report, parquet_path, report_path


def load_processed(path: Optional[Path] = None) -> pd.DataFrame:
    """Load the default processed restaurants parquet."""
    path = path or (DEFAULT_PROCESSED_DIR / DEFAULT_PARQUET_NAME)
    return pd.read_parquet(path)
