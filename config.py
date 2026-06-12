import os
from dotenv import load_dotenv

load_dotenv()

API_FOOTBALL_BASE = "https://v3.football.api-sports.io"
API_FOOTBALL_KEY  = os.getenv("API_FOOTBALL_KEY")
ANTHROPIC_KEY     = os.getenv("ANTHROPIC_API_KEY")
AWS_REGION        = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET         = os.getenv("S3_BUCKET_NAME", "fifa-predictions")
REDIS_URL         = os.getenv("REDIS_URL", "redis://localhost:6379")
DATABASE_URL      = os.getenv("DATABASE_URL", "sqlite:///data/fifa.db")
API_SECRET_KEY    = os.getenv("API_SECRET_KEY", "change-me-in-production")
ENVIRONMENT       = os.getenv("ENVIRONMENT", "development")

# FIFA World Cup 2026 — competition IDs on API-Football
COMPETITIONS = {
    "FIFA World Cup":      1,
    "UEFA Euro":           4,
    "Copa America":        9,
    "UEFA Nations League": 5,
    "FIFA Club World Cup": 15,
}

FLAG_CDN = "https://flagcdn.com/w80/{code}.png"

# Ensemble model weights — tune via backtesting
W_XGB     = 0.50
W_POISSON = 0.25
W_ODDS    = 0.25

# Feature columns expected by model
FEATURE_COLS = [
    "elo_diff",
    "home_form_points", "away_form_points",
    "home_form_scored",  "away_form_scored",
    "home_form_conceded","away_form_conceded",
    "h2h_win_rate",      "h2h_draw_rate",
    "prob_home",         "prob_draw",         "prob_away",
]
