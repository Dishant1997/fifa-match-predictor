"""Shared FastAPI dependencies."""
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

PROCESSED = Path("data/processed")

_cache: list[dict] | None = None


def get_predictions() -> list[dict]:
    global _cache
    if _cache is not None:
        return _cache
    path = PROCESSED / "predictions.parquet"
    if not path.exists():
        return []
    df = pd.read_parquet(path)
    df["date"] = df["date"].astype(str)
    df = df.drop(columns=["score_matrix"], errors="ignore")
    _cache = df.to_dict(orient="records")
    return _cache


def invalidate_predictions_cache() -> None:
    global _cache
    _cache = None
