"""
Full pipeline orchestrator.
Usage:
  python run_pipeline.py                  # all steps
  python run_pipeline.py --skip-render    # skip Playwright rendering
  python run_pipeline.py --skip-upload    # skip S3 upload
"""
import argparse
import asyncio
import logging
import sys
from pathlib import Path

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

PROCESSED = Path("data/processed")
PROCESSED.mkdir(parents=True, exist_ok=True)


async def main(skip_render: bool = False, skip_upload: bool = False) -> None:

    # ── Step 1: Historical data + ELO ────────────────────────────────────────
    logger.info("Step 1/6 — Loading historical results...")
    from pipeline.ingest import load_historical_results
    from pipeline.features import compute_elo

    historical = load_historical_results(season_range=(2022, 2026))
    if historical.empty:
        logger.error("No historical data. Run seed_historical first.")
        sys.exit(1)
    historical.to_parquet(PROCESSED / "historical_results.parquet", index=False)
    logger.info("  %d historical fixtures loaded", len(historical))

    elo = compute_elo(historical)
    logger.info("  ELO ratings for %d teams", len(elo))

    # ── Step 2: Upcoming fixtures ─────────────────────────────────────────────
    logger.info("Step 2/6 — Fetching upcoming fixtures...")
    from pipeline.ingest import fetch_all_upcoming_fixtures

    fixtures = fetch_all_upcoming_fixtures(season=2026)
    if fixtures.empty:
        logger.warning("No upcoming fixtures returned from API.")
    fixtures.to_parquet(PROCESSED / "upcoming_fixtures.parquet", index=False)
    logger.info("  %d upcoming fixtures", len(fixtures))

    # ── Step 3: Feature table ─────────────────────────────────────────────────
    logger.info("Step 3/6 — Building feature table...")
    from pipeline.features import build_feature_table

    features = build_feature_table(fixtures, historical, elo, live_odds=True)
    features.to_parquet(PROCESSED / "features.parquet", index=False)
    logger.info("  %d feature rows", len(features))

    # ── Step 4: Predictions ───────────────────────────────────────────────────
    logger.info("Step 4/6 — Running ensemble predictions...")
    from models.predict import predict_all

    predictions = predict_all()
    logger.info("  %d predictions generated", len(predictions))

    # ── Step 5: Render cards ──────────────────────────────────────────────────
    if not skip_render:
        logger.info("Step 5/6 — Rendering match cards...")
        from graphics.renderer import render_all
        paths = await render_all()
        logger.info("  %d cards rendered", len(paths))
    else:
        logger.info("Step 5/6 — Skipped render")

    # ── Step 6: Upload to S3 ──────────────────────────────────────────────────
    if not skip_upload:
        logger.info("Step 6/6 — Uploading to S3...")
        from publish.s3_uploader import upload_all_cards, upload_predictions_json
        from publish.site_builder import build_and_upload_index

        card_urls = upload_all_cards()
        upload_predictions_json()
        site_url = build_and_upload_index(card_urls)
        logger.info("  Site live: %s", site_url)
    else:
        logger.info("Step 6/6 — Skipped S3 upload")

    logger.info("=== Pipeline complete ===")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-render", action="store_true")
    parser.add_argument("--skip-upload", action="store_true")
    args = parser.parse_args()
    asyncio.run(main(skip_render=args.skip_render, skip_upload=args.skip_upload))
