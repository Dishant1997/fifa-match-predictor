"""Upload match card PNGs and JSON to S3."""
import json
import logging
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError

import pandas as pd

from config import AWS_REGION, S3_BUCKET

logger = logging.getLogger(__name__)

BASE_URL = f"https://{S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com"

_s3_client = None


def _s3():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client("s3", region_name=AWS_REGION)
    return _s3_client


def upload_file(
    local_path: Path,
    s3_key: str,
    content_type: str = "image/png",
    cache_ttl: int = 3600,
) -> str:
    try:
        _s3().upload_file(
            str(local_path),
            S3_BUCKET,
            s3_key,
            ExtraArgs={
                "ContentType": content_type,
                "CacheControl": f"max-age={cache_ttl}",
            },
        )
        url = f"{BASE_URL}/{s3_key}"
        logger.info("Uploaded → %s", url)
        return url
    except (BotoCoreError, ClientError) as exc:
        logger.error("S3 upload failed for %s: %s", s3_key, exc)
        raise


def upload_all_cards(image_dir: Path = Path("graphics/output")) -> dict[str, str]:
    urls: dict[str, str] = {}
    for png in sorted(image_dir.glob("*.png")):
        fixture_id = png.stem
        url = upload_file(png, f"cards/{fixture_id}.png", "image/png")
        urls[fixture_id] = url
    return urls


def upload_predictions_json(
    predictions_path: str = "data/processed/predictions.parquet",
) -> str:
    df = pd.read_parquet(predictions_path)
    df["date"] = df["date"].astype(str)
    # Drop score_matrix (large / not needed in JSON feed)
    df = df.drop(columns=["score_matrix"], errors="ignore")
    payload = df.to_dict(orient="records")

    local = Path("/tmp/predictions.json")
    local.write_text(json.dumps(payload, indent=2))
    return upload_file(local, "predictions.json", "application/json", cache_ttl=300)
