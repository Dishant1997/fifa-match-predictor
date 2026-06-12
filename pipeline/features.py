import logging
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.ingest import fetch_h2h, fetch_odds

logger = logging.getLogger(__name__)

PROCESSED_DIR = Path("data/processed")
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# ── ELO ──────────────────────────────────────────────────────────────────────

def compute_elo(
    results_df: pd.DataFrame,
    k: int = 32,
    initial: int = 1500,
) -> dict[str, float]:
    elo: dict[str, float] = {}

    def _get(team: str) -> float:
        return elo.get(team, float(initial))

    def _expected(ra: float, rb: float) -> float:
        return 1.0 / (1.0 + 10.0 ** ((rb - ra) / 400.0))

    for _, row in results_df.iterrows():
        h, a = row["home_team"], row["away_team"]
        hg, ag = row["home_goals"], row["away_goals"]
        ra, rb = _get(h), _get(a)
        ea = _expected(ra, rb)
        eb = 1.0 - ea
        if hg > ag:
            sa, sb = 1.0, 0.0
        elif hg < ag:
            sa, sb = 0.0, 1.0
        else:
            sa, sb = 0.5, 0.5
        elo[h] = ra + k * (sa - ea)
        elo[a] = rb + k * (sb - eb)

    return elo


# ── Form ──────────────────────────────────────────────────────────────────────

def compute_form(
    results_df: pd.DataFrame,
    team: str,
    n: int = 5,
) -> dict[str, float]:
    if results_df.empty or "home_team" not in results_df.columns:
        return {"form_points": 0.0, "form_scored": 0.0, "form_conceded": 0.0}
    mask = (results_df["home_team"] == team) | (results_df["away_team"] == team)
    recent = results_df[mask].sort_values("date").tail(n)
    if recent.empty:
        return {"form_points": 0.0, "form_scored": 0.0, "form_conceded": 0.0}

    points = scored = conceded = 0
    for _, r in recent.iterrows():
        if r["home_team"] == team:
            gs, gc = int(r["home_goals"]), int(r["away_goals"])
        else:
            gs, gc = int(r["away_goals"]), int(r["home_goals"])
        scored += gs
        conceded += gc
        if gs > gc:
            points += 3
        elif gs == gc:
            points += 1

    n_games = len(recent)
    return {
        "form_points":   float(points),
        "form_scored":   scored / n_games,
        "form_conceded": conceded / n_games,
    }


# ── H2H ──────────────────────────────────────────────────────────────────────

def h2h_stats(h2h_fixtures: list[dict], home_team: str) -> dict[str, float]:
    wins = draws = losses = 0
    for f in h2h_fixtures:
        hg = f["goals"]["home"]
        ag = f["goals"]["away"]
        if hg is None or ag is None:
            continue
        ht = f["teams"]["home"]["name"]
        if ht == home_team:
            if hg > ag:   wins += 1
            elif hg < ag: losses += 1
            else:         draws += 1
        else:
            if ag > hg:   wins += 1
            elif ag < hg: losses += 1
            else:         draws += 1
    total = wins + draws + losses or 1
    return {
        "h2h_win_rate":  wins / total,
        "h2h_draw_rate": draws / total,
        "h2h_loss_rate": losses / total,
    }


# ── Odds → implied probability ────────────────────────────────────────────────

def odds_to_prob(odds: dict) -> dict[str, float]:
    if not odds:
        return {"prob_home": 1 / 3, "prob_draw": 1 / 3, "prob_away": 1 / 3}
    raw = {
        "home": 1.0 / max(odds.get("Home", 3.0), 1.01),
        "draw": 1.0 / max(odds.get("Draw", 3.0), 1.01),
        "away": 1.0 / max(odds.get("Away", 3.0), 1.01),
    }
    total = sum(raw.values())
    return {
        "prob_home": raw["home"] / total,
        "prob_draw": raw["draw"] / total,
        "prob_away": raw["away"] / total,
    }


# ── Days rest ─────────────────────────────────────────────────────────────────

def days_rest(results_df: pd.DataFrame, team: str, match_date: pd.Timestamp) -> float:
    mask = (results_df["home_team"] == team) | (results_df["away_team"] == team)
    past = results_df[mask & (results_df["date"] < match_date)].sort_values("date")
    if past.empty:
        return 14.0
    last = past.iloc[-1]["date"]
    return float((match_date - last).days)


# ── Master feature builder ────────────────────────────────────────────────────

def build_feature_table(
    fixtures_df: pd.DataFrame,
    historical_df: pd.DataFrame,
    elo_ratings: dict[str, float],
    live_odds: bool = True,
) -> pd.DataFrame:
    rows = []
    for _, fix in fixtures_df.iterrows():
        home = fix["home_team"]
        away = fix["away_team"]

        elo_home = elo_ratings.get(home, 1500.0)
        elo_away = elo_ratings.get(away, 1500.0)

        home_form = compute_form(historical_df, home)
        away_form = compute_form(historical_df, away)

        # H2H — graceful fallback when API unavailable
        h2h_raw: list[dict] = []
        if live_odds:
            try:
                h2h_raw = fetch_h2h(int(fix["home_team_id"]), int(fix["away_team_id"]))
            except Exception as exc:
                logger.warning("H2H fetch failed for %s vs %s: %s", home, away, exc)
        h2h = h2h_stats(h2h_raw, home)

        # Odds — graceful fallback
        odds: dict = {}
        if live_odds:
            try:
                odds = fetch_odds(int(fix["fixture_id"]))
            except Exception as exc:
                logger.warning("Odds fetch failed for fixture %s: %s", fix["fixture_id"], exc)
        imp_prob = odds_to_prob(odds)

        match_date = pd.to_datetime(fix["date"], utc=True)
        rest_home = days_rest(historical_df, home, match_date)
        rest_away = days_rest(historical_df, away, match_date)

        row: dict = {
            "fixture_id":      fix["fixture_id"],
            "competition":     fix["competition"],
            "date":            fix["date"],
            "home_team":       home,
            "away_team":       away,
            "home_team_id":    fix["home_team_id"],
            "away_team_id":    fix["away_team_id"],
            "elo_home":        elo_home,
            "elo_away":        elo_away,
            "elo_diff":        elo_home - elo_away,
            "rest_home":       rest_home,
            "rest_away":       rest_away,
            **{f"home_{k}": v for k, v in home_form.items()},
            **{f"away_{k}": v for k, v in away_form.items()},
            **h2h,
            **imp_prob,
        }

        # Carry through goals if present (historical training rows)
        if "home_goals" in fix:
            row["home_goals"] = fix["home_goals"]
            row["away_goals"] = fix["away_goals"]

        rows.append(row)

    return pd.DataFrame(rows)
