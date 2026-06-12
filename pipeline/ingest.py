import json
import logging
import time
from pathlib import Path

import pandas as pd
import requests

from config import API_FOOTBALL_BASE, API_FOOTBALL_KEY, COMPETITIONS, FLAG_CDN

logger = logging.getLogger(__name__)

HEADERS = {
    "x-apisports-key": API_FOOTBALL_KEY or "",
    "x-rapidapi-host": "v3.football.api-sports.io",
}

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

FLAG_DIR = Path("data/flags")
FLAG_DIR.mkdir(parents=True, exist_ok=True)

TEAM_TO_ISO: dict[str, str] = {
    "Brazil": "br", "Argentina": "ar", "France": "fr",
    "England": "gb-eng", "Germany": "de", "Spain": "es",
    "Portugal": "pt", "Italy": "it", "Netherlands": "nl",
    "Uruguay": "uy", "Croatia": "hr", "Morocco": "ma",
    "Japan": "jp", "South Korea": "kr", "USA": "us",
    "Mexico": "mx", "Australia": "au", "Senegal": "sn",
    "Switzerland": "ch", "Belgium": "be", "Poland": "pl",
    "Denmark": "dk", "Serbia": "rs", "Ecuador": "ec",
    "Cameroon": "cm", "Ghana": "gh", "Tunisia": "tn",
    "Costa Rica": "cr", "Wales": "gb-wls", "Canada": "ca",
    "Qatar": "qa", "Iran": "ir", "Saudi Arabia": "sa",
    "Colombia": "co", "Chile": "cl", "Peru": "pe",
    "Venezuela": "ve", "Paraguay": "py", "Bolivia": "bo",
    "Czech Republic": "cz", "Austria": "at", "Hungary": "hu",
    "Romania": "ro", "Ukraine": "ua", "Turkey": "tr",
    "Sweden": "se", "Norway": "no", "Finland": "fi",
    "Scotland": "gb-sct", "Ireland": "ie", "Nigeria": "ng",
    "Ivory Coast": "ci", "Egypt": "eg", "Algeria": "dz",
    "South Africa": "za", "China": "cn", "India": "in",
}


def _get(url: str, params: dict, retries: int = 3) -> dict:
    for attempt in range(retries):
        try:
            resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            logger.warning("API call failed (attempt %d/%d): %s", attempt + 1, retries, exc)
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"API call to {url} failed after {retries} attempts")


def fetch_fixtures(league_id: int, season: int, next_n: int = 50) -> list[dict]:
    data = _get(
        f"{API_FOOTBALL_BASE}/fixtures",
        {"league": league_id, "season": season, "next": next_n},
    )["response"]
    out = RAW_DIR / f"fixtures_{league_id}_{season}.json"
    out.write_text(json.dumps(data, indent=2))
    return data


def fetch_all_upcoming_fixtures(season: int = 2026) -> pd.DataFrame:
    rows = []
    for comp_name, league_id in COMPETITIONS.items():
        try:
            fixtures = fetch_fixtures(league_id, season)
        except RuntimeError as exc:
            logger.error("Skipping %s: %s", comp_name, exc)
            continue
        for f in fixtures:
            rows.append({
                "fixture_id":   f["fixture"]["id"],
                "competition":  comp_name,
                "league_id":    league_id,
                "date":         f["fixture"]["date"],
                "venue":        (f["fixture"].get("venue") or {}).get("name", ""),
                "home_team":    f["teams"]["home"]["name"],
                "home_team_id": f["teams"]["home"]["id"],
                "away_team":    f["teams"]["away"]["name"],
                "away_team_id": f["teams"]["away"]["id"],
                "home_goals":   f["goals"]["home"],
                "away_goals":   f["goals"]["away"],
                "status":       f["fixture"]["status"]["short"],
            })
    df = pd.DataFrame(rows)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"], utc=True)
    return df


def fetch_historical_fixtures(league_id: int, season: int, last: int = 200) -> list[dict]:
    data = _get(
        f"{API_FOOTBALL_BASE}/fixtures",
        {"league": league_id, "season": season, "last": last, "status": "FT"},
    )["response"]
    out = RAW_DIR / f"historical_{league_id}_{season}.json"
    out.write_text(json.dumps(data, indent=2))
    return data


def fetch_team_stats(team_id: int, league_id: int, season: int) -> dict:
    return _get(
        f"{API_FOOTBALL_BASE}/teams/statistics",
        {"team": team_id, "league": league_id, "season": season},
    )["response"]


def fetch_h2h(team1_id: int, team2_id: int, last: int = 10) -> list[dict]:
    return _get(
        f"{API_FOOTBALL_BASE}/fixtures/headtohead",
        {"h2h": f"{team1_id}-{team2_id}", "last": last},
    )["response"]


def fetch_standings(league_id: int, season: int) -> list[dict]:
    return _get(
        f"{API_FOOTBALL_BASE}/standings",
        {"league": league_id, "season": season},
    )["response"]


def fetch_injuries(team_id: int, league_id: int, season: int) -> list[dict]:
    return _get(
        f"{API_FOOTBALL_BASE}/injuries",
        {"team": team_id, "league": league_id, "season": season},
    )["response"]


def fetch_odds(fixture_id: int, bookmaker: int = 6) -> dict:
    """Bookmaker 6 = Bet365. Returns 1X2 market odds."""
    data = _get(
        f"{API_FOOTBALL_BASE}/odds",
        {"fixture": fixture_id, "bookmaker": bookmaker, "bet": 1},
    )["response"]
    if not data:
        return {}
    try:
        values = data[0]["bookmakers"][0]["bets"][0]["values"]
        return {v["value"]: float(v["odd"]) for v in values}
    except (IndexError, KeyError):
        return {}


def download_flag(team_name: str) -> Path | None:
    iso = TEAM_TO_ISO.get(team_name)
    if not iso:
        return None
    dest = FLAG_DIR / f"{iso}.png"
    if dest.exists():
        return dest
    try:
        r = requests.get(FLAG_CDN.format(code=iso), timeout=10)
        if r.status_code == 200:
            dest.write_bytes(r.content)
            return dest
    except requests.RequestException:
        pass
    return None


def load_historical_results(season_range: tuple[int, int] = (2022, 2026)) -> pd.DataFrame:
    """Load / fetch historical results across all competitions into one DataFrame."""
    rows = []
    start, end = season_range
    for comp_name, league_id in COMPETITIONS.items():
        for season in range(start, end + 1):
            cached = RAW_DIR / f"historical_{league_id}_{season}.json"
            if cached.exists():
                fixtures = json.loads(cached.read_text())
            else:
                try:
                    fixtures = fetch_historical_fixtures(league_id, season)
                except RuntimeError as exc:
                    logger.warning("No historical data for %s %s: %s", comp_name, season, exc)
                    continue
            for f in fixtures:
                if f["fixture"]["status"]["short"] != "FT":
                    continue
                rows.append({
                    "fixture_id":   f["fixture"]["id"],
                    "competition":  comp_name,
                    "league_id":    league_id,
                    "date":         f["fixture"]["date"],
                    "home_team":    f["teams"]["home"]["name"],
                    "home_team_id": f["teams"]["home"]["id"],
                    "away_team":    f["teams"]["away"]["name"],
                    "away_team_id": f["teams"]["away"]["id"],
                    "home_goals":   f["goals"]["home"],
                    "away_goals":   f["goals"]["away"],
                })
    df = pd.DataFrame(rows)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"], utc=True)
        df = df.dropna(subset=["home_goals", "away_goals"])
        df[["home_goals", "away_goals"]] = df[["home_goals", "away_goals"]].astype(int)
        df = df.sort_values("date").reset_index(drop=True)
    return df
