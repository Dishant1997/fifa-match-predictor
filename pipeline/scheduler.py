"""Daily pipeline scheduler. Run as a long-lived process."""
import logging
import time

import schedule

from pipeline.ingest import fetch_all_upcoming_fixtures, load_historical_results
from pipeline.features import build_feature_table, compute_elo
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

PROCESSED = Path("data/processed")


def daily_pipeline() -> None:
    logger.info("=== Daily pipeline start ===")
    try:
        historical = load_historical_results(season_range=(2022, 2026))
        if not historical.empty:
            historical.to_parquet(PROCESSED / "historical_results.parquet", index=False)

        elo = compute_elo(historical) if not historical.empty else {}

        fixtures = fetch_all_upcoming_fixtures(season=2026)
        fixtures.to_parquet(PROCESSED / "upcoming_fixtures.parquet", index=False)
        logger.info("Fetched %d upcoming fixtures", len(fixtures))

        features = build_feature_table(fixtures, historical, elo, live_odds=True)
        features.to_parquet(PROCESSED / "features.parquet", index=False)
        logger.info("Feature table written (%d rows)", len(features))
    except Exception:
        logger.exception("Daily pipeline failed")
    logger.info("=== Daily pipeline done ===")


schedule.every().day.at("06:00").do(daily_pipeline)


if __name__ == "__main__":
    daily_pipeline()
    while True:
        schedule.run_pending()
        time.sleep(60)
