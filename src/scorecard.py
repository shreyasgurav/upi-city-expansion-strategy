"""City scorecard: five pillars, each scaled 0 to 100, then a weighted sum.

Pillar        Metric (from metrics.city_metrics)          Direction
size          average of two scaled scores:               higher is better
              urban_pop_2011 (Census, not tied to any app)
              registered_merchants (Pulse, PhonePe only)
growth        txn_yoy                                     higher is better
engagement    txn_per_user_per_quarter                    higher is better
competition   merchants_per_1k_people_2011                LOWER is better (fewer shops already signed up)
ops_ease      ops_ease (judgement, 1 to 5)                higher is better, fixed scale (1 -> 0, 5 -> 100)

Min-max scaling: the best candidate gets 100 and the worst gets 0 on each data pillar. This
only ranks cities against each other. It does not say a city is "good" in absolute terms.
The same formulas are written into the Excel model, so the two can be checked against each other.

Why size is not "transactions": Pulse only counts PhonePe. Bengaluru shows about 5 times
Mumbai's PhonePe transactions, which says more about PhonePe's share in Karnataka than about
the size of Bengaluru. Census population does not depend on any app, so it carries half of
the size score.
"""
from __future__ import annotations

import pandas as pd

SIZE_PARTS = {"urban_pop_2011": True, "registered_merchants": True}
PILLARS = {
    "growth": ("txn_yoy", True),
    "engagement": ("txn_per_user_per_quarter", True),
    "competition": ("merchants_per_1k_people_2011", False),
}

ALT_WEIGHTS = {
    "default": None,
    "equal": {"size": 0.2, "growth": 0.2, "engagement": 0.2, "ops_ease": 0.2, "competition": 0.2},
    "size heavy": {"size": 0.50, "growth": 0.20, "engagement": 0.10, "ops_ease": 0.10, "competition": 0.10},
    "growth heavy": {"size": 0.20, "growth": 0.45, "engagement": 0.10, "ops_ease": 0.15, "competition": 0.10},
    "no judgement (ops 0)": {"size": 0.35, "growth": 0.30, "engagement": 0.175, "ops_ease": 0.0, "competition": 0.175},
    "ops heavy": {"size": 0.25, "growth": 0.20, "engagement": 0.10, "ops_ease": 0.35, "competition": 0.10},
}


def minmax(s: pd.Series, higher_is_better: bool = True) -> pd.Series:
    lo, hi = s.min(), s.max()
    if hi == lo:
        return pd.Series(50.0, index=s.index)
    scaled = 100 * (s - lo) / (hi - lo)
    return scaled if higher_is_better else 100 - scaled


def ops_scale(x: pd.Series) -> pd.Series:
    return 100 * (x - 1) / 4


def score(metrics: pd.DataFrame, weights: dict) -> pd.DataFrame:
    if abs(sum(weights.values()) - 1) > 1e-9:
        raise ValueError(f"weights must add up to 1, got {sum(weights.values())}")
    d = metrics.copy()
    d["score_size"] = sum(minmax(d[c], up) for c, up in SIZE_PARTS.items()) / len(SIZE_PARTS)
    for pillar, (col, up) in PILLARS.items():
        d[f"score_{pillar}"] = minmax(d[col], up)
    d["score_ops_ease"] = ops_scale(d["ops_ease"])
    d["total_score"] = sum(weights[p] * d[f"score_{p}"] for p in weights)
    d["rank"] = d["total_score"].rank(ascending=False, method="min").astype(int)
    return d.sort_values("rank").reset_index(drop=True)


def rank_stability(metrics: pd.DataFrame, default_weights: dict, n_picks: int = 3) -> pd.DataFrame:
    """Top picks under several weight sets: does the answer depend on the weights?"""
    rows = []
    for name, w in ALT_WEIGHTS.items():
        s = score(metrics, w or default_weights)
        rows.append({"weights": name, **{f"pick_{i + 1}": s.city.iloc[i] for i in range(n_picks)},
                     "next": s.city.iloc[n_picks]})
    return pd.DataFrame(rows)
