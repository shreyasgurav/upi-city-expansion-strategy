"""Step 2 and 3: city metrics (EDA) and the scorecard.

Writes to data/processed/:
    city_quarter.csv           candidates + Mumbai and Pune, one row per city and quarter
    city_metrics.csv           one row per city (candidates and home cities)
    district_latest.csv        every district, latest-year metrics (for the map)
    national_quarter.csv       India totals by quarter and payment type
    scorecard.csv              candidates only, with pillar scores and rank
    scorecard_weight_check.csv top 3 under other weight sets
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from config import CANDIDATES, HOME, LATEST, N_PICKS, PROCESSED, WEIGHTS  # noqa: E402
from metrics import city_metrics, city_quarter, window  # noqa: E402
from scorecard import rank_stability, score  # noqa: E402


def district_latest(txn, reg, latest):
    l4q, p4q = window(latest), window(latest, offset=4)
    cur = txn[txn.period.isin(l4q)].groupby(["state", "district"])[["txn_count", "txn_amount_inr"]].sum()
    prev = txn[txn.period.isin(p4q)].groupby(["state", "district"]).txn_count.sum().rename("txn_prev_l4q")
    # A district only gets a growth figure if it has all 8 quarters (new districts do not).
    nq = txn[txn.period.isin(l4q + p4q)].groupby(["state", "district"]).period.nunique().rename("n_quarters")
    r = reg[reg.period == latest].set_index(["state", "district"])[["registered_users", "registered_merchants"]]
    d = cur.join(prev).join(nq).join(r).reset_index()
    d["txn_yoy"] = (d.txn_count / d.txn_prev_l4q - 1).where(d.n_quarters == 8)
    d["avg_txn_value_inr"] = d.txn_amount_inr / d.txn_count
    d["txn_per_user_per_quarter"] = d.txn_count / 4 / d.registered_users
    d["merchants_per_1k_users"] = 1000 * d.registered_merchants / d.registered_users
    return d.rename(columns={"txn_count": "txn_l4q", "txn_amount_inr": "amount_l4q_inr"})


def national(by_type):
    n = by_type.groupby(["period", "txn_type"]).txn_count.sum().unstack()
    n["total"] = n.sum(axis=1)
    n["retail_share"] = n["Retail"] / n["total"]
    return n.reset_index()


def main():
    txn = pd.read_csv(PROCESSED / "district_quarter_txn.csv")
    reg = pd.read_csv(PROCESSED / "district_quarter_users.csv")
    by_type = pd.read_csv(PROCESSED / "state_quarter_txn_by_type.csv")

    allc = {**CANDIDATES, **HOME}
    cq = city_quarter(txn, reg, allc)
    cq["is_candidate"] = cq.city.isin(CANDIDATES)
    cq.to_csv(PROCESSED / "city_quarter.csv", index=False)

    m = city_metrics(cq, allc, by_type, LATEST)
    m["is_candidate"] = m.city.isin(CANDIDATES)
    m.to_csv(PROCESSED / "city_metrics.csv", index=False)
    district_latest(txn, reg, LATEST).to_csv(PROCESSED / "district_latest.csv", index=False)
    national(by_type).to_csv(PROCESSED / "national_quarter.csv", index=False)

    sc = score(m[m.is_candidate].reset_index(drop=True), WEIGHTS)
    sc.to_csv(PROCESSED / "scorecard.csv", index=False)
    stab = rank_stability(m[m.is_candidate].reset_index(drop=True), WEIGHTS, N_PICKS)
    stab.to_csv(PROCESSED / "scorecard_weight_check.csv", index=False)

    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:,.3f}".format):
        print(m[["city", "txn_l4q", "txn_yoy", "txn_cagr_3y", "avg_txn_value_inr", "txn_per_user_per_quarter",
                 "registered_merchants", "merchant_yoy", "merchants_per_1k_people_2011", "state_retail_share",
                 "est_retail_txn_l4q"]].to_string(index=False))
        print()
        print(sc[["rank", "city", "score_size", "score_growth", "score_engagement", "score_competition",
                  "score_ops_ease", "total_score"]].to_string(index=False))
        print()
        print(stab.to_string(index=False))


if __name__ == "__main__":
    main()
