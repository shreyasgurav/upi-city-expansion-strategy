"""City metrics built from the processed Pulse tables. Pure functions, so they are easy to test.

Every metric uses the last four quarters ("L4Q") where it can, so a festive quarter does not
make one city look better than another.
"""
from __future__ import annotations

import pandas as pd


def quarters_back(period: str, n: int) -> str:
    """'2026Q3', 4 -> '2025Q3'."""
    return str(pd.Period(period, freq="Q") - n)


def window(latest: str, n: int = 4, offset: int = 0) -> list[str]:
    """The n quarters ending `offset` quarters before `latest`, oldest first."""
    end = pd.Period(latest, freq="Q") - offset
    return [str(end - i) for i in range(n - 1, -1, -1)]


def yoy(cur: float, prev: float) -> float:
    return cur / prev - 1 if prev else float("nan")


def cagr(end: float, start: float, years: float) -> float:
    if start <= 0 or years <= 0:
        return float("nan")
    return (end / start) ** (1 / years) - 1


def city_quarter(txn: pd.DataFrame, reg: pd.DataFrame, cities: dict) -> pd.DataFrame:
    """Sum the mapped districts into one row per city and quarter."""
    rows = []
    for city, c in cities.items():
        t = txn[(txn.state == c["state"]) & txn.district.isin(c["districts"])]
        r = reg[(reg.state == c["state"]) & reg.district.isin(c["districts"])]
        found = set(t.district.unique())
        missing = set(c["districts"]) - found
        if missing:
            raise ValueError(f"{city}: districts not found in Pulse data: {missing}")
        g = t.groupby("period")[["txn_count", "txn_amount_inr"]].sum()
        g = g.join(r.groupby("period")[["registered_users", "registered_merchants"]].sum(min_count=1))
        g["city"] = city
        rows.append(g.reset_index())
    out = pd.concat(rows, ignore_index=True)
    return out[["city", "period", "txn_count", "txn_amount_inr", "registered_users", "registered_merchants"]]


def retail_share(by_type: pd.DataFrame, periods: list[str]) -> pd.Series:
    """Share of transactions that are 'Retail' (payments to merchants), by state, over the given quarters."""
    d = by_type[by_type.period.isin(periods)]
    piv = d.pivot_table(index="state", columns="txn_type", values="txn_count", aggfunc="sum")
    return piv["Retail"] / piv.sum(axis=1)


def city_metrics(cq: pd.DataFrame, cities: dict, by_type: pd.DataFrame, latest: str) -> pd.DataFrame:
    l4q, p4q, b4q = window(latest), window(latest, offset=4), window(latest, offset=12)
    rs = retail_share(by_type, l4q)
    rows = []
    for city, c in cities.items():
        d = cq[cq.city == city].set_index("period")
        txn_l4q = d.loc[l4q, "txn_count"].sum()
        txn_p4q = d.loc[p4q, "txn_count"].sum()
        txn_b4q = d.loc[b4q, "txn_count"].sum()
        amt_l4q = d.loc[l4q, "txn_amount_inr"].sum()
        users = d.loc[latest, "registered_users"]
        merch = d.loc[latest, "registered_merchants"]
        merch_prev = d.loc[quarters_back(latest, 4), "registered_merchants"]
        share = rs[c["state"]]
        rows.append({
            "city": city, "state": c["state"], "districts": " + ".join(c["districts"]),
            "population_2011": c["population_2011"], "urban_pop_2011": c.get("urban_pop_2011"),
            "txn_l4q": txn_l4q, "txn_prev_l4q": txn_p4q, "txn_l4q_3y_ago": txn_b4q,
            "amount_l4q_inr": amt_l4q,
            "txn_yoy": yoy(txn_l4q, txn_p4q),
            "txn_cagr_3y": cagr(txn_l4q, txn_b4q, 3),
            "avg_txn_value_inr": amt_l4q / txn_l4q,
            "registered_users": users, "registered_merchants": merch,
            "merchant_yoy": yoy(merch, merch_prev),
            "txn_per_user_per_quarter": txn_l4q / 4 / users,
            "merchants_per_1k_users": 1000 * merch / users,
            "merchants_per_1k_people_2011": 1000 * merch / c["population_2011"],
            "state_retail_share": share,
            "est_retail_txn_l4q": txn_l4q * share,
            "ops_ease": c.get("ops_ease"), "ops_note": c.get("ops_note"),
        })
    return pd.DataFrame(rows)
