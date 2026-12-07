import pandas as pd
import pytest

from metrics import cagr, window, yoy
from scorecard import minmax, ops_scale, rank_stability, score

W = {"size": 0.3, "growth": 0.25, "engagement": 0.15, "ops_ease": 0.15, "competition": 0.15}


def toy():
    return pd.DataFrame({
        "city": ["A", "B", "C"],
        "urban_pop_2011": [300, 200, 100], "registered_merchants": [30, 20, 10],
        "txn_yoy": [0.1, 0.2, 0.3], "txn_per_user_per_quarter": [10, 20, 30],
        "merchants_per_1k_people_2011": [100, 50, 10], "ops_ease": [1, 3, 5]})


def test_minmax_direction():
    s = pd.Series([1, 2, 3])
    assert minmax(s).tolist() == [0, 50, 100]
    assert minmax(s, higher_is_better=False).tolist() == [100, 50, 0]
    assert (minmax(pd.Series([4, 4])) == 50).all()


def test_ops_scale_fixed():
    assert ops_scale(pd.Series([1, 3, 5])).tolist() == [0, 50, 100]


def test_score_values():
    s = score(toy(), W).set_index("city")
    # C: size 0, growth 100, engagement 100, competition 100 (fewest merchants per person), ops 100
    assert s.loc["C", "total_score"] == pytest.approx(0.25 * 100 + 0.15 * 100 + 0.15 * 100 + 0.15 * 100)
    assert s.loc["A", "total_score"] == pytest.approx(0.3 * 100)
    assert s.loc["C", "rank"] == 1


def test_weights_must_sum_to_one():
    with pytest.raises(ValueError):
        score(toy(), dict(W, size=0.5))


def test_rank_stability_shape():
    r = rank_stability(toy(), W, n_picks=2)
    assert {"weights", "pick_1", "pick_2", "next"} <= set(r.columns)


def test_growth_helpers():
    assert yoy(120, 100) == pytest.approx(0.2)
    assert cagr(133.1, 100, 3) == pytest.approx(0.1)
    assert window("2026Q3") == ["2025Q4", "2026Q1", "2026Q2", "2026Q3"]
    assert window("2026Q3", offset=4)[-1] == "2025Q3"
