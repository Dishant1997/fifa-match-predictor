"""FastAPI application entry point."""
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from api.routes.predictions import router as predictions_router
from api.routes.pipeline import router as pipeline_router
from api.schemas import HealthResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="FIFA Match Predictor API",
    description="World Cup 2026 match predictions — XGBoost + Poisson + Market ensemble",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Static: rendered match card PNGs
CARDS_DIR = Path("graphics/output")
CARDS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/cards", StaticFiles(directory=str(CARDS_DIR)), name="cards")

# Static: React frontend (populated after `npm run build`)
FRONTEND_DIST = Path("frontend/dist")
if FRONTEND_DIST.exists():
    app.mount("/app", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")

app.include_router(predictions_router, prefix="/api/v1")
app.include_router(pipeline_router,    prefix="/api/v1")


@app.get("/", include_in_schema=False)
def root():
    index = FRONTEND_DIST / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return JSONResponse({"message": "FIFA Predictor API — visit /docs"})


@app.get("/api/v1/health", response_model=HealthResponse, tags=["health"])
def health():
    from api.deps import get_predictions
    model_loaded = Path("models/saved/xgb_model.pkl").exists()
    try:
        preds = get_predictions()
        n = len(preds)
    except Exception:
        n = 0
    return HealthResponse(
        status="ok",
        model_loaded=model_loaded,
        predictions_available=n,
    )
