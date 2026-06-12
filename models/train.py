"""Train the XGBoost outcome classifier on historical feature data."""
import logging
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, log_loss
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from xgboost import XGBClassifier

from config import FEATURE_COLS

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

MODEL_DIR = Path("models/saved")
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def prepare_labels(df: pd.DataFrame) -> np.ndarray:
    """0 = home win, 1 = draw, 2 = away win."""
    conditions = [
        df["home_goals"] > df["away_goals"],
        df["home_goals"] == df["away_goals"],
        df["home_goals"] < df["away_goals"],
    ]
    return np.select(conditions, [0, 1, 2]).astype(int)


def train(
    features_path: str = "data/processed/historical_features.parquet",
    model_out: str = "models/saved/xgb_model.pkl",
) -> XGBClassifier:
    df = pd.read_parquet(features_path)
    available = [c for c in FEATURE_COLS if c in df.columns]
    df = df.dropna(subset=available + ["home_goals", "away_goals"])

    X = df[available].astype(float)
    y = prepare_labels(df)

    logger.info("Training on %d samples, %d features", len(X), len(available))

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = XGBClassifier(
        n_estimators=500,
        max_depth=4,
        learning_rate=0.04,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=3,
        gamma=0.1,
        reg_alpha=0.1,
        reg_lambda=1.0,
        eval_metric="mlogloss",
        early_stopping_rounds=30,
        random_state=42,
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    preds = model.predict(X_test)
    proba = model.predict_proba(X_test)
    acc = accuracy_score(y_test, preds)
    ll = log_loss(y_test, proba)
    logger.info("Test accuracy: %.3f  log-loss: %.3f", acc, ll)

    # Cross-validated accuracy
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(
        XGBClassifier(
            n_estimators=model.best_iteration or 200,
            max_depth=4,
            learning_rate=0.04,
            eval_metric="mlogloss",
            random_state=42,
        ),
        X, y, cv=cv, scoring="accuracy",
    )
    logger.info("5-fold CV accuracy: %.3f ± %.3f", cv_scores.mean(), cv_scores.std())

    with open(model_out, "wb") as f:
        pickle.dump(model, f)
    logger.info("Model saved → %s", model_out)

    # Save feature importance
    importances = pd.Series(
        model.feature_importances_, index=available
    ).sort_values(ascending=False)
    importances.to_csv(MODEL_DIR / "feature_importance.csv")
    logger.info("Feature importances:\n%s", importances.to_string())

    return model


if __name__ == "__main__":
    train()
