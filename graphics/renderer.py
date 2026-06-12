"""Render match cards to 1200×630 PNG using Playwright."""
import asyncio
import base64
import logging
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader

from pipeline.ingest import download_flag

logger = logging.getLogger(__name__)

TEMPLATE_DIR = Path("graphics/templates")
OUTPUT_DIR   = Path("graphics/output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=True,
)

_GREY_1PX = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
    "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def _flag_data_uri(team_name: str) -> str:
    path = download_flag(team_name)
    if path and path.exists():
        b64 = base64.b64encode(path.read_bytes()).decode()
        return f"data:image/png;base64,{b64}"
    return _GREY_1PX


def _build_context(prediction: dict) -> dict:
    home_p = float(prediction.get("prob_home_win", 1 / 3))
    draw_p = float(prediction.get("prob_draw",     1 / 3))
    away_p = float(prediction.get("prob_away_win", 1 / 3))

    home_pct = round(home_p * 100)
    draw_pct = round(draw_p * 100)
    away_pct = 100 - home_pct - draw_pct

    elo_diff = int(round(
        float(prediction.get("elo_home", 1500)) -
        float(prediction.get("elo_away", 1500))
    ))

    return dict(
        competition    = prediction.get("competition", ""),
        date           = pd.to_datetime(prediction["date"]).strftime("%B %d, %Y"),
        home_team      = prediction["home_team"],
        away_team      = prediction["away_team"],
        home_flag      = _flag_data_uri(prediction["home_team"]),
        away_flag      = _flag_data_uri(prediction["away_team"]),
        home_pct       = home_pct,
        draw_pct       = draw_pct,
        away_pct       = away_pct,
        predicted_score = prediction.get("predicted_score", "?–?"),
        xg_home        = prediction.get("xg_home", "—"),
        xg_away        = prediction.get("xg_away", "—"),
        narrative      = prediction.get("narrative", ""),
        home_elo       = int(round(float(prediction.get("elo_home", 1500)))),
        away_elo       = int(round(float(prediction.get("elo_away", 1500)))),
        elo_diff       = f"{'+' if elo_diff >= 0 else ''}{elo_diff}",
        h2h_rate       = round(float(prediction.get("h2h_win_rate", 0.33)) * 100),
        home_form_pts  = int(prediction.get("home_form_points", 0)),
        away_form_pts  = int(prediction.get("away_form_points", 0)),
    )


async def render_card(prediction: dict) -> Path:
    from playwright.async_api import async_playwright

    template = jinja_env.get_template("match_card.html")
    ctx = _build_context(prediction)
    html = template.render(**ctx)

    out_path = OUTPUT_DIR / f"{prediction['fixture_id']}.png"

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = await browser.new_page(viewport={"width": 1200, "height": 630})
        await page.set_content(html, wait_until="networkidle")
        await page.screenshot(path=str(out_path), full_page=False, type="png")
        await browser.close()

    logger.info("Rendered → %s", out_path)
    return out_path


async def render_all(
    predictions_path: str = "data/processed/predictions.parquet",
) -> list[Path]:
    df = pd.read_parquet(predictions_path)
    paths: list[Path] = []
    for _, row in df.iterrows():
        try:
            p = await render_card(row.to_dict())
            paths.append(p)
        except Exception as exc:
            logger.error("Render failed for fixture %s: %s", row.get("fixture_id"), exc)
    return paths


if __name__ == "__main__":
    asyncio.run(render_all())
