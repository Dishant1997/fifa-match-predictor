import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(monkeypatch):
    # Provide mock predictions so the API doesn't need real data files
    mock_preds = [
        {
            "fixture_id": 1001,
            "competition": "FIFA World Cup",
            "date": "2026-06-15T15:00:00+00:00",
            "home_team": "Brazil",
            "away_team": "Argentina",
            "prob_home_win": 0.45,
            "prob_draw": 0.25,
            "prob_away_win": 0.30,
            "predicted_score": "2-1",
            "xg_home": 1.9,
            "xg_away": 1.1,
            "narrative": "Brazil enter as favourites.",
            "elo_home": 1820.0,
            "elo_away": 1795.0,
            "h2h_win_rate": 0.55,
            "home_form_points": 12.0,
            "away_form_points": 9.0,
        }
    ]
    import api.deps as deps
    monkeypatch.setattr(deps, "_predictions_cache", lambda: mock_preds)

    from api.main import app
    return TestClient(app)


class TestHealthEndpoint:
    def test_health_ok(self, client):
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"


class TestPredictionsEndpoint:
    def test_list_returns_data(self, client):
        r = client.get("/api/v1/predictions")
        assert r.status_code == 200
        body = r.json()
        assert "predictions" in body
        assert "total" in body

    def test_filter_by_competition(self, client):
        r = client.get("/api/v1/predictions?competition=FIFA+World+Cup")
        assert r.status_code == 200

    def test_filter_by_team(self, client):
        r = client.get("/api/v1/predictions?team=Brazil")
        assert r.status_code == 200

    def test_get_single_fixture(self, client):
        r = client.get("/api/v1/predictions/1001")
        assert r.status_code == 200
        data = r.json()
        assert data["fixture_id"] == 1001

    def test_missing_fixture_404(self, client):
        r = client.get("/api/v1/predictions/9999")
        assert r.status_code == 404

    def test_pagination(self, client):
        r = client.get("/api/v1/predictions?limit=1&offset=0")
        assert r.status_code == 200
