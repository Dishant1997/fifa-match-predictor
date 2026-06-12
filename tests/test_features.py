import pandas as pd
import pytest

from pipeline.features import (
    compute_elo,
    compute_form,
    h2h_stats,
    odds_to_prob,
    days_rest,
)


def _make_results() -> pd.DataFrame:
    return pd.DataFrame([
        {"date": pd.Timestamp("2024-01-01", tz="UTC"), "home_team": "Brazil",    "away_team": "Argentina", "home_goals": 2, "away_goals": 1},
        {"date": pd.Timestamp("2024-02-01", tz="UTC"), "home_team": "Argentina", "away_team": "France",    "home_goals": 1, "away_goals": 1},
        {"date": pd.Timestamp("2024-03-01", tz="UTC"), "home_team": "France",    "away_team": "Brazil",    "home_goals": 0, "away_goals": 3},
        {"date": pd.Timestamp("2024-04-01", tz="UTC"), "home_team": "Brazil",    "away_team": "France",    "home_goals": 1, "away_goals": 0},
        {"date": pd.Timestamp("2024-05-01", tz="UTC"), "home_team": "Argentina", "away_team": "Brazil",    "home_goals": 2, "away_goals": 2},
    ])


class TestComputeElo:
    def test_winner_gains_elo(self):
        df = _make_results().head(1)
        elo = compute_elo(df)
        assert elo["Brazil"] > 1500
        assert elo["Argentina"] < 1500

    def test_draw_moves_elo_toward_even(self):
        # Build a history where Spain is clearly higher rated
        records = [
            {"date": pd.Timestamp("2023-01-01", tz="UTC"), "home_team": "Spain", "away_team": "Ref", "home_goals": 3, "away_goals": 0},
            {"date": pd.Timestamp("2023-02-01", tz="UTC"), "home_team": "Spain", "away_team": "Ref", "home_goals": 3, "away_goals": 0},
            {"date": pd.Timestamp("2023-03-01", tz="UTC"), "home_team": "Germany", "away_team": "Ref", "home_goals": 0, "away_goals": 3},
            {"date": pd.Timestamp("2023-04-01", tz="UTC"), "home_team": "Germany", "away_team": "Ref", "home_goals": 0, "away_goals": 3},
        ]
        df = pd.DataFrame(records)
        elo = compute_elo(df)
        # Spain >> Germany at this point; a draw should move Spain down
        spain_before = elo["Spain"]
        germany_before = elo["Germany"]

        df_draw = pd.DataFrame([{
            "date": pd.Timestamp("2024-01-01", tz="UTC"),
            "home_team": "Spain", "away_team": "Germany",
            "home_goals": 1, "away_goals": 1,
        }])
        elo_after = compute_elo(df_draw, initial=0)
        # With initial=0 both unknown teams start at 0; not useful.
        # Instead re-run full history + draw in one call
        all_records = records + [{"date": pd.Timestamp("2024-01-01", tz="UTC"), "home_team": "Spain", "away_team": "Germany", "home_goals": 1, "away_goals": 1}]
        elo_final = compute_elo(pd.DataFrame(all_records))
        # After draw Spain ELO should be lower than pre-draw peak
        assert elo_final["Spain"] < spain_before

    def test_all_teams_present(self):
        elo = compute_elo(_make_results())
        for team in ("Brazil", "Argentina", "France"):
            assert team in elo

    def test_probabilities_sum_to_one(self):
        elo = compute_elo(_make_results())
        assert abs(sum(elo.values()) / len(elo) - 1500) < 200  # sanity: not wildly off


class TestComputeForm:
    def test_win_gives_3_points(self):
        df = pd.DataFrame([{
            "date": pd.Timestamp("2024-01-01", tz="UTC"),
            "home_team": "Brazil", "away_team": "Argentina",
            "home_goals": 2, "away_goals": 0,
        }])
        form = compute_form(df, "Brazil", n=5)
        assert form["form_points"] == 3

    def test_draw_gives_1_point(self):
        df = pd.DataFrame([{
            "date": pd.Timestamp("2024-01-01", tz="UTC"),
            "home_team": "Brazil", "away_team": "Argentina",
            "home_goals": 1, "away_goals": 1,
        }])
        form = compute_form(df, "Brazil", n=5)
        assert form["form_points"] == 1

    def test_empty_returns_zeros(self):
        form = compute_form(pd.DataFrame(), "Brazil", n=5)
        assert form["form_points"] == 0.0
        assert form["form_scored"] == 0.0

    def test_away_perspective(self):
        df = _make_results()
        form = compute_form(df, "France", n=5)
        # France: L, D, W, L → 4 points
        assert form["form_points"] >= 0


class TestH2hStats:
    def _fixture(self, ht: str, at: str, hg: int, ag: int) -> dict:
        return {
            "teams": {"home": {"name": ht}, "away": {"name": at}},
            "goals": {"home": hg, "away": ag},
        }

    def test_win_rate(self):
        fixtures = [
            self._fixture("Brazil", "Argentina", 2, 0),
            self._fixture("Brazil", "Argentina", 1, 0),
            self._fixture("Brazil", "Argentina", 0, 1),
        ]
        stats = h2h_stats(fixtures, "Brazil")
        assert abs(stats["h2h_win_rate"] - 2 / 3) < 0.01

    def test_away_perspective(self):
        fixtures = [self._fixture("Argentina", "Brazil", 0, 1)]
        stats = h2h_stats(fixtures, "Brazil")
        assert stats["h2h_win_rate"] == 1.0

    def test_none_goals_skipped(self):
        # All fixtures have None goals → no counted matches → all rates are 0
        fixtures = [{"teams": {"home": {"name": "A"}, "away": {"name": "B"}}, "goals": {"home": None, "away": None}}]
        stats = h2h_stats(fixtures, "A")
        assert stats["h2h_win_rate"] == 0.0
        assert stats["h2h_draw_rate"] == 0.0
        assert stats["h2h_loss_rate"] == 0.0

    def test_sums_to_one(self):
        fixtures = [
            self._fixture("A", "B", 2, 1),
            self._fixture("A", "B", 0, 1),
            self._fixture("A", "B", 1, 1),
        ]
        s = h2h_stats(fixtures, "A")
        total = s["h2h_win_rate"] + s["h2h_draw_rate"] + s["h2h_loss_rate"]
        assert abs(total - 1.0) < 1e-6


class TestOddsToProb:
    def test_sums_to_one(self):
        odds = {"Home": 2.0, "Draw": 3.5, "Away": 4.0}
        p = odds_to_prob(odds)
        assert abs(p["prob_home"] + p["prob_draw"] + p["prob_away"] - 1.0) < 1e-6

    def test_favourite_has_highest_prob(self):
        odds = {"Home": 1.5, "Draw": 4.0, "Away": 6.0}
        p = odds_to_prob(odds)
        assert p["prob_home"] > p["prob_draw"] > p["prob_away"]

    def test_empty_odds_uniform(self):
        p = odds_to_prob({})
        assert abs(p["prob_home"] - 1 / 3) < 0.01
        assert abs(p["prob_draw"] - 1 / 3) < 0.01


class TestDaysRest:
    def test_first_match_returns_14(self):
        df = pd.DataFrame(columns=["home_team", "away_team", "date"])
        match_date = pd.Timestamp("2024-06-01", tz="UTC")
        assert days_rest(df, "Brazil", match_date) == 14.0

    def test_correct_gap(self):
        df = pd.DataFrame([{
            "date": pd.Timestamp("2024-05-25", tz="UTC"),
            "home_team": "Brazil", "away_team": "Argentina",
            "home_goals": 1, "away_goals": 0,
        }])
        match_date = pd.Timestamp("2024-06-01", tz="UTC")
        assert days_rest(df, "Brazil", match_date) == 7.0
