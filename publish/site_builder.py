"""Build and upload the static prediction index page to S3."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from jinja2 import Template

from publish.s3_uploader import BASE_URL, upload_file

INDEX_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <meta name="description" content="FIFA World Cup 2026 match predictions"/>
  <title>⚽ FIFA Predictor 2026</title>
  <style>
    *{box-sizing:border-box;margin:0;padding:0}
    body{background:#0b1120;color:#f1f5f9;font-family:system-ui,-apple-system,sans-serif;padding:40px 20px;min-height:100vh}
    .hero{text-align:center;padding:40px 0 48px}
    .hero h1{font-size:clamp(24px,4vw,40px);font-weight:900;letter-spacing:-1px}
    .hero h1 span{color:#818cf8}
    .hero p{color:#64748b;margin-top:8px;font-size:14px}
    .badge{display:inline-block;background:rgba(251,191,36,.1);color:#fbbf24;border:1px solid rgba(251,191,36,.2);border-radius:20px;padding:3px 10px;font-size:11px;font-weight:700;letter-spacing:1px;margin-left:8px}
    .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:20px;max-width:1200px;margin:0 auto}
    .card{border-radius:12px;overflow:hidden;box-shadow:0 8px 32px rgba(0,0,0,.5);transition:transform .2s}
    .card:hover{transform:translateY(-2px)}
    .card img{width:100%;display:block}
    .meta{background:#0f172a;padding:10px 14px;font-size:12px;color:#64748b;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px}
    .prob{display:flex;gap:12px}
    .prob span{font-weight:600}
    .ph{color:#818cf8}.pd{color:#64748b}.pa{color:#f472b6}
    footer{text-align:center;color:#1e293b;font-size:11px;margin-top:60px}
  </style>
</head>
<body>
  <div class="hero">
    <h1>⚽ FIFA <span>Predictor</span> <span class="badge">2026</span></h1>
    <p>Updated {{ updated }} · XGBoost + Poisson + Market Ensemble · {{ count }} predictions</p>
  </div>
  <div class="grid">
    {% for m in matches %}
    <div class="card">
      <img src="{{ m.image_url }}" alt="{{ m.home_team }} vs {{ m.away_team }}" loading="lazy"/>
      <div class="meta">
        <span>{{ m.competition }} · {{ m.date }}</span>
        <div class="prob">
          <span class="ph">{{ m.home_team }} {{ m.home_pct }}%</span>
          <span class="pd">Draw {{ m.draw_pct }}%</span>
          <span class="pa">{{ m.away_team }} {{ m.away_pct }}%</span>
        </div>
      </div>
    </div>
    {% endfor %}
  </div>
  <footer>Predictions are probabilistic, not guaranteed. For informational purposes only.</footer>
</body>
</html>
"""


def build_and_upload_index(
    card_urls: dict[str, str],
    predictions_path: str = "data/processed/predictions.parquet",
) -> str:
    df = pd.read_parquet(predictions_path)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%B %d, %Y")

    matches = []
    for _, row in df.iterrows():
        fid = str(row["fixture_id"])
        url = card_urls.get(fid)
        if not url:
            continue
        matches.append({
            "image_url":  url,
            "competition": row["competition"],
            "date":        row["date"],
            "home_team":   row["home_team"],
            "away_team":   row["away_team"],
            "home_pct":    round(row["prob_home_win"] * 100),
            "draw_pct":    round(row["prob_draw"]     * 100),
            "away_pct":    round(row["prob_away_win"] * 100),
        })

    html = Template(INDEX_TEMPLATE).render(
        matches=matches,
        count=len(matches),
        updated=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    )

    local = Path("/tmp/index.html")
    local.write_text(html)
    return upload_file(local, "index.html", "text/html", cache_ttl=300)
