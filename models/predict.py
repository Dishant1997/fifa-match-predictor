"""Ensemble prediction: XGBoost + Poisson + market odds."""
import logging
import pickle
from functools import lru_cache
from pathlib import Path

import anthropic
import numpy as np
import pandas as pd
from scipy.stats import poisson

from config import ANTHROPIC_KEY, FEATURE_COLS, W_ODDS, W_POISSON, W_XGB

logger = logging.getLogger(__name__)
MODEL_PATH = Path("models/saved/xgb_model.pkl")


@lru_cache(maxsize=1)
def _load_model():
    with open(MODEL_PATH, "rb") as f:
        return pickle.load(f)


# ── Poisson ───────────────────────────────────────────────────────────────────

def poisson_predict(
    home_attack: float,
    home_defence: float,
    away_attack: float,
    away_defence: float,
    home_advantage: float = 1.25,
) -> dict:
    """
    Dixon-Coles style Poisson model.
    home_advantage multiplier on home lambda (historical ~1.25 for neutral-site intl).
    """
    lambda_home = max(home_attack * away_defence * home_advantage, 0.01)
    lambda_away = max(away_attack * home_defence, 0.01)

    max_goals = 9
    prob_matrix = np.zeros((max_goals, max_goals))
    for i in range(max_goals):
        for j in range(max_goals):
            prob_matrix[i][j] = poisson.pmf(i, lambda_home) * poisson.pmf(j, lambda_away)

    # Normalise (truncated at max_goals)
    prob_matrix /= prob_matrix.sum()

    idx = np.unravel_index(np.argmax(prob_matrix), prob_matrix.shape)

    return {
        "poisson_home":    float(np.sum(np.tril(prob_matrix, -1))),
        "poisson_draw":    float(np.sum(np.diag(prob_matrix))),
        "poisson_away":    float(np.sum(np.triu(prob_matrix, 1))),
        "predicted_score": f"{idx[0]}–{idx[1]}",
        "xg_home":         round(lambda_home, 2),
        "xg_away":         round(lambda_away, 2),
        "score_matrix":    prob_matrix.tolist(),
    }


# ── Ensemble ──────────────────────────────────────────────────────────────────

def ensemble_predict(feature_row: pd.Series) -> dict:
    available = [c for c in FEATURE_COLS if c in feature_row.index]
    row_data = feature_row[available].fillna(0).values.reshape(1, -1)

    xgb_probs = _load_model().predict_proba(row_data)[0]

    # Pad to 3 classes if model only saw 2
    if len(xgb_probs) == 2:
        xgb_probs = np.array([xgb_probs[0], 0.0, xgb_probs[1]])

    form_scored_h  = max(float(feature_row.get("home_form_scored", 1.2)), 0.01)
    form_conc_h    = max(float(feature_row.get("home_form_conceded", 1.0)), 0.1)
    form_scored_a  = max(float(feature_row.get("away_form_scored", 1.0)), 0.01)
    form_conc_a    = max(float(feature_row.get("away_form_conceded", 1.2)), 0.1)

    poisson_out = poisson_predict(
        home_attack  = form_scored_h,
        home_defence = 1.0 / form_conc_h,
        away_attack  = form_scored_a,
        away_defence = 1.0 / form_conc_a,
    )

    odds_probs = np.array([
        float(feature_row.get("prob_home", 1 / 3)),
        float(feature_row.get("prob_draw", 1 / 3)),
        float(feature_row.get("prob_away", 1 / 3)),
    ])

    p_arr = np.array([poisson_out["poisson_home"], poisson_out["poisson_draw"], poisson_out["poisson_away"]])

    blended = W_XGB * xgb_probs + W_POISSON * p_arr + W_ODDS * odds_probs
    blended = np.clip(blended, 1e-6, 1.0)
    blended /= blended.sum()

    return {
        "prob_home_win":   round(float(blended[0]), 4),
        "prob_draw":       round(float(blended[1]), 4),
        "prob_away_win":   round(float(blended[2]), 4),
        "predicted_score": poisson_out["predicted_score"],
        "xg_home":         poisson_out["xg_home"],
        "xg_away":         poisson_out["xg_away"],
        "score_matrix":    poisson_out["score_matrix"],
        # Component breakdown for transparency
        "xgb_home":        round(float(xgb_probs[0]), 4),
        "xgb_draw":        round(float(xgb_probs[1]), 4),
        "xgb_away":        round(float(xgb_probs[2]), 4),
        "poisson_home":    round(poisson_out["poisson_home"], 4),
        "poisson_draw":    round(poisson_out["poisson_draw"], 4),
        "poisson_away":    round(poisson_out["poisson_away"], 4),
    }


# ── LLM narrative ─────────────────────────────────────────────────────────────

def generate_narrative(home: str, away: str, prediction: dict) -> str:
    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
        prompt = (
            f"You are a football analyst. Write a 2-sentence match preview for:\n\n"
            f"{home} vs {away}\n\n"
            f"Model predictions:\n"
            f"- {home} win: {prediction['prob_home_win']*100:.1f}%\n"
            f"- Draw: {prediction['prob_draw']*100:.1f}%\n"
            f"- {away} win: {prediction['prob_away_win']*100:.1f}%\n"
            f"- Predicted score: {prediction['predicted_score']}\n"
            f"- xG: {home} {prediction['xg_home']} — {away} {prediction['xg_away']}\n\n"
            "Be direct, punchy, analytical. No fluff. Max 55 words."
        )
        msg = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=120,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text.strip()
    except Exception as exc:
        logger.warning("Narrative generation failed: %s", exc)
        fav = home if prediction["prob_home_win"] > prediction["prob_away_win"] else away
        return f"{fav} enter as favourites. Model projects a {prediction['predicted_score']} result."


# ── Batch predict ─────────────────────────────────────────────────────────────

def predict_all(
    features_path: str = "data/processed/features.parquet",
    out_path: str = "data/processed/predictions.parquet",
) -> pd.DataFrame:
    df = pd.read_parquet(features_path)
    results = []
    for _, row in df.iterrows():
        try:
            pred = ensemble_predict(row)
        except Exception as exc:
            logger.error("Prediction failed for fixture %s: %s", row.get("fixture_id"), exc)
            continue
        pred["narrative"]   = generate_narrative(row["home_team"], row["away_team"], pred)
        pred["fixture_id"]  = row["fixture_id"]
        pred["home_team"]   = row["home_team"]
        pred["away_team"]   = row["away_team"]
        pred["competition"] = row["competition"]
        pred["date"]        = row["date"]
        results.append(pred)

    out = pd.DataFrame(results)
    out.to_parquet(out_path, index=False)
    logger.info("Predictions written → %s (%d fixtures)", out_path, len(out))
    return out
