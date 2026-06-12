import numpy as np
import pytest

from models.predict import poisson_predict, ensemble_predict
import pandas as pd


class TestPoissonPredict:
    def test_probs_sum_to_one(self):
        out = poisson_predict(1.5, 0.8, 1.1, 0.9)
        total = out["poisson_home"] + out["poisson_draw"] + out["poisson_away"]
        assert abs(total - 1.0) < 1e-4

    def test_strong_team_higher_prob(self):
        strong = poisson_predict(3.0, 1.0, 0.5, 0.5)
        weak   = poisson_predict(0.5, 0.5, 3.0, 1.0)
        assert strong["poisson_home"] > strong["poisson_away"]
        assert weak["poisson_away"]   > weak["poisson_home"]

    def test_score_format(self):
        out = poisson_predict(1.5, 0.8, 1.1, 0.9)
        assert "–" in out["predicted_score"]
        parts = out["predicted_score"].split("–")
        assert all(p.isdigit() for p in parts)

    def test_xg_positive(self):
        out = poisson_predict(1.5, 0.8, 1.1, 0.9)
        assert out["xg_home"] > 0
        assert out["xg_away"] > 0

    def test_score_matrix_shape(self):
        out = poisson_predict(1.5, 0.8, 1.1, 0.9)
        matrix = np.array(out["score_matrix"])
        assert matrix.shape == (9, 9)
        assert abs(matrix.sum() - 1.0) < 1e-4


class TestEnsemblePredict:
    def _row(self) -> pd.Series:
        return pd.Series({
            "elo_diff": 50.0,
            "home_form_points": 9.0, "away_form_points": 6.0,
            "home_form_scored": 2.0, "away_form_scored": 1.2,
            "home_form_conceded": 0.8, "away_form_conceded": 1.4,
            "h2h_win_rate": 0.6, "h2h_draw_rate": 0.2,
            "prob_home": 0.55, "prob_draw": 0.2, "prob_away": 0.25,
        })

    def test_probs_sum_to_one(self, tmp_path, monkeypatch):
        # Patch model to avoid needing a trained pkl
        import models.predict as mp
        class FakeModel:
            def predict_proba(self, X):
                return np.array([[0.5, 0.2, 0.3]])
        monkeypatch.setattr(mp, "_load_model", lambda: FakeModel())

        out = ensemble_predict(self._row())
        total = out["prob_home_win"] + out["prob_draw"] + out["prob_away_win"]
        assert abs(total - 1.0) < 1e-4

    def test_output_keys_present(self, monkeypatch):
        import models.predict as mp
        class FakeModel:
            def predict_proba(self, X):
                return np.array([[0.5, 0.2, 0.3]])
        monkeypatch.setattr(mp, "_load_model", lambda: FakeModel())

        out = ensemble_predict(self._row())
        for key in ("prob_home_win", "prob_draw", "prob_away_win", "predicted_score", "xg_home", "xg_away"):
            assert key in out
