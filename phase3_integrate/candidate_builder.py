"""Filter restaurants and build LLM-ready candidate payloads."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Optional

import pandas as pd

from phase1_data_input.ingest import DEFAULT_PROCESSED_DIR, load_processed
from phase1_data_input.schema import DEFAULT_PARQUET_NAME
from phase2_user_input.schema import RecommendationRequest
from phase3_integrate.schema import (
    DEFAULT_MAX_CANDIDATES,
    DISH_LIKED_MAX_LENGTH,
    CandidatePayload,
    IntegrationMessages,
    IntegrationResult,
)

logger = logging.getLogger(__name__)


def default_parquet_path() -> Path:
    return DEFAULT_PROCESSED_DIR / DEFAULT_PARQUET_NAME


def _truncate_dish_liked(text: object, max_len: int = DISH_LIKED_MAX_LENGTH) -> str:
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    value = str(text).strip()
    if len(value) <= max_len:
        return value
    return value[: max_len - 3] + "..."


def _row_to_payload(row: pd.Series) -> CandidatePayload:
    rate = row.get("rate")
    votes = row.get("votes")
    return CandidatePayload(
        id=str(row["restaurant_id"]),
        name=str(row["name"]),
        rate=float(rate) if pd.notna(rate) else None,
        votes=int(votes) if pd.notna(votes) else None,
        cost_for_two=int(row["cost_for_two"]),
        cuisines=str(row.get("cuisines") or ""),
        location=str(row.get("location") or ""),
        rest_type=str(row.get("rest_type") or ""),
        dish_liked=_truncate_dish_liked(row.get("dish_liked")),
        online_order=row.get("online_order") if pd.notna(row.get("online_order")) else None,
        book_table=row.get("book_table") if pd.notna(row.get("book_table")) else None,
    )


def filter_restaurants(
    df: pd.DataFrame,
    city: str,
    max_price: int,
    min_price: int = 0,
) -> pd.DataFrame:
    """Apply city and price filters from architecture Step 3."""
    mask = (
        (df["city_normalized"] == city)
        & (df["cost_for_two"] <= max_price)
        & (df["cost_for_two"] >= min_price)
    )
    return df.loc[mask].copy()


def pretruncate_for_llm(
    df: pd.DataFrame,
    max_candidates: int = DEFAULT_MAX_CANDIDATES,
) -> tuple[pd.DataFrame, bool]:
    """Keep top rows by votes then rating when over the LLM cap."""
    if len(df) <= max_candidates:
        return df, False

    working = df.copy()
    working["_rate_sort"] = working["rate"].fillna(-1.0)
    working["_votes_sort"] = working["votes"].fillna(0)
    working = working.sort_values(
        by=["_votes_sort", "_rate_sort", "cost_for_two"],
        ascending=[False, False, True],
    )
    trimmed = working.head(max_candidates).drop(columns=["_rate_sort", "_votes_sort"])
    return trimmed, True


def build_candidate_payloads(df: pd.DataFrame) -> list[CandidatePayload]:
    """Convert filtered rows to LLM context objects."""
    return [_row_to_payload(row) for _, row in df.iterrows()]


def integrate_request(
    request: RecommendationRequest,
    df: Optional[pd.DataFrame] = None,
    parquet_path: Optional[Path] = None,
    max_candidates: int = DEFAULT_MAX_CANDIDATES,
    min_price: int = 0,
) -> IntegrationResult:
    """
    Full Phase 3 pipeline: filter → truncate → payload list.

    Loads parquet when `df` is not provided.
    """
    start = time.perf_counter()
    data = df if df is not None else load_processed(parquet_path or default_parquet_path())

    filtered = filter_restaurants(
        data,
        city=request.city,
        max_price=request.max_price,
        min_price=min_price,
    )
    total_matched = len(filtered)

    truncated_df, truncated = pretruncate_for_llm(filtered, max_candidates=max_candidates)
    candidates = build_candidate_payloads(truncated_df)

    elapsed_ms = (time.perf_counter() - start) * 1000
    message = ""
    if total_matched == 0:
        message = IntegrationMessages.EMPTY.format(
            city=request.city,
            max_price=request.max_price,
        )

    logger.info(
        "integrate city=%s max_price=%s matched=%s sent=%s truncated=%s ms=%.2f",
        request.city,
        request.max_price,
        total_matched,
        len(candidates),
        truncated,
        elapsed_ms,
    )

    return IntegrationResult(
        request=request,
        candidates=candidates,
        total_matched=total_matched,
        truncated=truncated,
        filter_time_ms=elapsed_ms,
        message=message,
    )


def get_candidates(
    city: str,
    max_price: int,
    min_price: int = 0,
    parquet_path: Optional[Path] = None,
    max_candidates: int = DEFAULT_MAX_CANDIDATES,
    df: Optional[pd.DataFrame] = None,
) -> IntegrationResult:
    """Public API: city + max_price → integration result."""
    request = RecommendationRequest(city=city, max_price=max_price)
    return integrate_request(
        request,
        df=df,
        parquet_path=parquet_path,
        max_candidates=max_candidates,
        min_price=min_price,
    )
