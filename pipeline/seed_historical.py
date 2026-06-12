"""
One-time script: fetch 3 years of historical results and build training features.
Run once before training: python -m pipeline.seed_historical
"""
import logging
from pathlib import Path

import pandas as pd

from pipeline.ingest import load_historical_results
from pipeline.features import build_feature_table, compute_elo

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

PROCESSED = Path("data/processed")
PROCESSED.mkdir(parents=True, exist_ok=True)


def main() -> None:
    logger.info("Loading historical results (2022-2025)...")
    df = load_historical_results(season_range=(2022, 2025))
    if df.empty:
        logger.error("No historical data fetched. Check API key and rate limits.")
        return

    logger.info("Fetched %d historical fixtures", len(df))
    df.to_parquet(PROCESSED / "historical_results.parquet", index=False)

    logger.info("Computing ELO ratings...")
    elo = compute_elo(df)
    logger.info("ELO computed for %d teams", len(elo))

    logger.info("Building historical feature table (no live odds)...")
    features = build_feature_table(df, df, elo, live_odds=False)
    features.to_parquet(PROCESSED / "historical_features.parquet", index=False)
    logger.info("Wrote %d feature rows → data/processed/historical_features.parquet", len(features))


if __name__ == "__main__":
    main()
