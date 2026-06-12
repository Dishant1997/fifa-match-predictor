import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from api.deps import get_predictions
from api.schemas import MatchPrediction, PredictionListResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/predictions", tags=["predictions"])

S3_BASE = None  # injected at startup

CARD_OUTPUT = Path("graphics/output")


def _attach_card_url(pred: dict) -> dict:
    """Attach local or S3 card URL."""
    fid = str(pred.get("fixture_id", ""))
    local = CARD_OUTPUT / f"{fid}.png"
    if local.exists():
        pred["card_url"] = f"/cards/{fid}.png"
    return pred


@router.get("", response_model=PredictionListResponse)
def list_predictions(
    competition: Optional[str] = Query(None, description="Filter by competition name"),
    team: Optional[str] = Query(None, description="Filter by team name (home or away)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    preds = get_predictions()
    if competition:
        preds = [p for p in preds if competition.lower() in p.get("competition", "").lower()]
    if team:
        tl = team.lower()
        preds = [
            p for p in preds
            if tl in p.get("home_team", "").lower() or tl in p.get("away_team", "").lower()
        ]

    preds = [_attach_card_url(p) for p in preds]
    total = len(preds)
    page  = preds[offset: offset + limit]

    return PredictionListResponse(
        total=total,
        predictions=[MatchPrediction(**p) for p in page],
    )


@router.get("/{fixture_id}", response_model=MatchPrediction)
def get_prediction(fixture_id: int):
    preds = get_predictions()
    for p in preds:
        if int(p.get("fixture_id", -1)) == fixture_id:
            _attach_card_url(p)
            return MatchPrediction(**p)
    raise HTTPException(status_code=404, detail=f"Fixture {fixture_id} not found")
