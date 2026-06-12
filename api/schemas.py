from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class MatchPrediction(BaseModel):
    fixture_id:    int
    competition:   str
    date:          str
    home_team:     str
    away_team:     str
    prob_home_win: float = Field(ge=0, le=1)
    prob_draw:     float = Field(ge=0, le=1)
    prob_away_win: float = Field(ge=0, le=1)
    predicted_score: str
    xg_home:       float
    xg_away:       float
    narrative:     str
    # Component model outputs
    xgb_home:      Optional[float] = None
    xgb_draw:      Optional[float] = None
    xgb_away:      Optional[float] = None
    poisson_home:  Optional[float] = None
    poisson_draw:  Optional[float] = None
    poisson_away:  Optional[float] = None
    # Feature context
    elo_home:      Optional[float] = None
    elo_away:      Optional[float] = None
    h2h_win_rate:  Optional[float] = None
    home_form_points: Optional[float] = None
    away_form_points: Optional[float] = None
    card_url:      Optional[str] = None


class PredictionListResponse(BaseModel):
    total:       int
    predictions: list[MatchPrediction]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    predictions_available: int


class PipelineRunResponse(BaseModel):
    status: str
    message: str
