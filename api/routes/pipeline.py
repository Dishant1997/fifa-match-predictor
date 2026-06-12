"""Admin endpoints to trigger pipeline runs."""
import asyncio
import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Header

from api.deps import invalidate_predictions_cache
from api.schemas import PipelineRunResponse
from config import API_SECRET_KEY

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["admin"])


def _require_secret(x_api_key: str = Header(...)):
    if x_api_key != API_SECRET_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")


async def _run_full_pipeline():
    """Background task: ingest → features → predict → render."""
    try:
        from pipeline.ingest import fetch_all_upcoming_fixtures, load_historical_results
        from pipeline.features import build_feature_table, compute_elo
        from models.predict import predict_all
        from graphics.renderer import render_all

        PROCESSED = Path("data/processed")
        historical = load_historical_results(season_range=(2022, 2026))
        if not historical.empty:
            historical.to_parquet(PROCESSED / "historical_results.parquet", index=False)
        elo = compute_elo(historical) if not historical.empty else {}

        fixtures = fetch_all_upcoming_fixtures(season=2026)
        fixtures.to_parquet(PROCESSED / "upcoming_fixtures.parquet", index=False)

        features = build_feature_table(fixtures, historical, elo, live_odds=True)
        features.to_parquet(PROCESSED / "features.parquet", index=False)

        predict_all()
        await render_all()

        invalidate_predictions_cache()
        logger.info("Pipeline complete")
    except Exception:
        logger.exception("Background pipeline failed")


@router.post("/run-pipeline", response_model=PipelineRunResponse)
def trigger_pipeline(
    background_tasks: BackgroundTasks,
    _: str = Depends(_require_secret),
):
    background_tasks.add_task(_run_full_pipeline)
    return PipelineRunResponse(
        status="accepted",
        message="Pipeline queued as background task",
    )


@router.post("/invalidate-cache", response_model=PipelineRunResponse)
def invalidate_cache(_: str = Depends(_require_secret)):
    invalidate_predictions_cache()
    return PipelineRunResponse(status="ok", message="Prediction cache cleared")
