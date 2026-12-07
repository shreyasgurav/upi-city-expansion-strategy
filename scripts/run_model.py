"""Step 4 and 5: market sizing, unit economics, city P&L, scenarios and sensitivity.

Reads data/processed/scorecard.csv and city_metrics.csv. Writes to data/processed/:
    unit_economics.csv      one row per scenario (and metro / non-metro cost)
    market_sizing.csv       TAM / SAM / SOM per city and scenario, with the Pulse cross-check
    city_pnl_monthly.csv    24 months per city and scenario
    city_pnl_summary.csv    one row per city and scenario
    tornado.csv             LTV/CAC when one input moves to its bear or bull value
    twoway_cac_churn.csv    payback months for a grid of sales cost and churn
    decision.csv            scorecard rank + base and bear P&L, and the final picks
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from assumptions import METRO, ROWS, SCENARIOS, scenario  # noqa: E402
from config import CANDIDATES, N_PICKS, PROCESSED  # noqa: E402
from unit_economics import (breakeven_merchants, city_pnl, ltv_to_cac, payback_churn_adjusted, pnl_summary,  # noqa: E402
                            sizing, unit_table)

TORNADO_INPUTS = ["rental", "churn", "sales_cac", "device_cost", "app_attach"]
CAC_GRID = [400, 550, 700, 850, 1000, 1150]
CHURN_GRID = [0.010, 0.015, 0.020, 0.025, 0.030, 0.040, 0.050]


def main():
    metrics = pd.read_csv(PROCESSED / "city_metrics.csv").set_index("city")
    sc = pd.read_csv(PROCESSED / "scorecard.csv")

    ue = []
    for s in SCENARIOS:
        a = scenario(s)
        for label, idx in [("non-metro", 1.0), ("metro", a["metro_index"])]:
            ue.append({"scenario": s, "cost": label, **unit_table(a, idx)})
    pd.DataFrame(ue).to_csv(PROCESSED / "unit_economics.csv", index=False)

    sizing_rows, monthly, summary = [], [], []
    for s in SCENARIOS:
        a = scenario(s)
        for city, c in CANDIDATES.items():
            z = sizing(c["urban_pop_2011"], a)
            pulse = metrics.loc[city, "registered_merchants"]
            sizing_rows.append({"scenario": s, "city": city, "urban_pop_2011": c["urban_pop_2011"], **z,
                                "pulse_registered_merchants": pulse, "pulse_to_tam": pulse / z["tam_shops"]})
            p = city_pnl(city, c["urban_pop_2011"], a)
            p.insert(0, "scenario", s)
            monthly.append(p)
            summary.append({"scenario": s, **pnl_summary(p), "som_shops": z["som_shops"],
                            "breakeven_active_merchants": breakeven_merchants(a, city), "metro": city in METRO})
    pd.DataFrame(sizing_rows).to_csv(PROCESSED / "market_sizing.csv", index=False)
    pd.concat(monthly).to_csv(PROCESSED / "city_pnl_monthly.csv", index=False)
    summ = pd.DataFrame(summary)
    summ.to_csv(PROCESSED / "city_pnl_summary.csv", index=False)

    # Tornado: move one input at a time to its bear and bull value, keep the rest at base.
    base = scenario("Base")
    lookup = {r[1]: r for r in ROWS}
    t = []
    for k in TORNADO_INPUTS:
        r = lookup[k]
        lo = dict(base, **{k: r[6]})
        hi = dict(base, **{k: r[5]})
        t.append({"input": r[2], "key": k, "base_value": r[4], "bear_value": r[6], "bull_value": r[5],
                  "ltv_cac_base": ltv_to_cac(base), "ltv_cac_at_bear": ltv_to_cac(lo), "ltv_cac_at_bull": ltv_to_cac(hi),
                  "payback_at_bear": payback_churn_adjusted(lo), "payback_at_bull": payback_churn_adjusted(hi)})
    t = pd.DataFrame(t)
    t["swing"] = (t.ltv_cac_at_bull - t.ltv_cac_at_bear).abs()
    t.sort_values("swing", ascending=False).to_csv(PROCESSED / "tornado.csv", index=False)

    # Two-way: payback (months, allowing for churn) for sales cost x churn, other inputs at base.
    grid = pd.DataFrame(index=pd.Index(CAC_GRID, name="sales_cac"), columns=CHURN_GRID, dtype=float)
    for cac in CAC_GRID:
        for ch in CHURN_GRID:
            grid.loc[cac, ch] = payback_churn_adjusted(base, churn=ch, cac=cac)
    grid.columns = [f"churn_{c:.3f}" for c in CHURN_GRID]
    grid.to_csv(PROCESSED / "twoway_cac_churn.csv")

    # Decision: scorecard rank first, then keep only cities whose base-case P&L covers its monthly
    # costs within 24 months.
    d = sc[["rank", "city", "total_score"]].merge(
        summ[summ.scenario == "Base"][["city", "breakeven_month", "som_shops", "breakeven_active_merchants",
                                       "active_m24", "peak_cash_need", "cumulative_cash_m24"]], on="city")
    for s in ["Bull", "Bear"]:
        d = d.merge(summ[summ.scenario == s][["city", "breakeven_month"]].rename(
            columns={"breakeven_month": f"breakeven_month_{s.lower()}"}), on="city")
    # How long until the city pays back all the cash put in (a longer, 60-month run of the same P&L).
    base = scenario("Base")
    cash_back = {}
    for city in d.city:
        long = city_pnl(city, CANDIDATES[city]["urban_pop_2011"], base, months=60)
        pos = long[long.cumulative_cash >= 0]
        cash_back[city] = int(pos.month.iloc[0]) if len(pos) else None
    d["cash_payback_month_base"] = d.city.map(cash_back)
    d["viable_base"] = d.breakeven_month.notna()
    d = d.sort_values("rank")
    picks = d[d.viable_base].head(N_PICKS).city.tolist()
    d["pick"] = d.city.isin(picks)
    d.to_csv(PROCESSED / "decision.csv", index=False)

    # Do the picks survive other scorecard weights, once the same P&L test is applied?
    from scorecard import ALT_WEIGHTS, score
    from config import WEIGHTS
    viable = set(d[d.viable_base].city)
    rows = []
    for wname, w in ALT_WEIGHTS.items():
        s_ = score(metrics.reset_index()[metrics.reset_index().city.isin(CANDIDATES)].reset_index(drop=True), w or WEIGHTS)
        top = s_[s_.city.isin(viable)].city.head(N_PICKS).tolist()
        rows.append({"weights": wname, **{f"pick_{i + 1}": c for i, c in enumerate(top)}})
    wc = pd.DataFrame(rows)
    wc.to_csv(PROCESSED / "picks_weight_check.csv", index=False)
    print(wc.to_string(index=False))

    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:,.2f}".format):
        print(pd.DataFrame(ue).to_string(index=False))
        print()
        print(t.drop(columns=["key"]).to_string(index=False))
        print()
        print(grid.to_string())
        print()
        print(d.to_string(index=False))
        print("\nPICKS:", picks)


if __name__ == "__main__":
    main()
