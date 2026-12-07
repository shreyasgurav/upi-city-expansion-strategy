"""Step 1: turn the Pulse JSON files into three flat tables, and check them.

Writes to data/processed/:
    district_quarter_txn.csv        state, district, period, txn_count, txn_amount_inr
    district_quarter_users.csv      state, district, period, registered_users, registered_merchants
    state_quarter_txn_by_type.csv   state, period, txn_type (P2P / Retail / Utility), txn_count
    check_totals.csv                district sums vs Pulse state totals, by quarter
    quality_flags.csv               rows worth a second look (see docs/data_quality.md)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from config import PROCESSED  # noqa: E402
from pulse_parser import (parse_district_registered, parse_district_txn, parse_state_txn_by_type,  # noqa: E402
                          parse_state_txn_totals)

KEY = ["state", "district", "period"]


def state_slug(name: str) -> str:
    """'andaman & nicobar islands' (map file) -> 'andaman-&-nicobar-islands' (folder name)."""
    return name.strip().lower().replace(" ", "-")


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    txn = parse_district_txn()
    users = parse_district_registered("user")
    merch = parse_district_registered("merchant")
    by_type = parse_state_txn_by_type()
    state_tot = parse_state_txn_totals()

    for name, d in [("txn", txn), ("users", users), ("merchants", merch)]:
        dup = d.duplicated(KEY).sum()
        assert dup == 0, f"{name}: {dup} duplicate district-quarter rows"

    txn_out = txn[["state", "district", "district_raw", "year", "quarter", "period", "txn_count", "txn_amount_inr"]]
    txn_out.to_csv(PROCESSED / "district_quarter_txn.csv", index=False)

    reg = users.merge(merch[KEY + ["registered_merchants"]], on=KEY, how="outer")
    reg[["year", "quarter"]] = reg.period.str.extract(r"(\d{4})Q(\d)").astype(int).values
    reg = reg[["state", "district", "year", "quarter", "period", "registered_users", "registered_merchants"]]
    reg.to_csv(PROCESSED / "district_quarter_users.csv", index=False)
    by_type.to_csv(PROCESSED / "state_quarter_txn_by_type.csv", index=False)

    # Check 1: districts add up to the state totals Pulse publishes, every quarter.
    dsum = txn.groupby(["state", "period"], as_index=False)[["txn_count", "txn_amount_inr"]].sum()
    state_tot["state"] = state_tot.state_name.map(state_slug)
    state_tot["period"] = pd.PeriodIndex.from_fields(year=state_tot.year, quarter=state_tot.quarter, freq="Q").astype(str)
    chk = dsum.merge(state_tot[["state", "period", "state_txn_count", "state_txn_amount_inr"]], on=["state", "period"], how="outer")
    # Check 2: P2P + Retail + Utility add up to the same state total.
    tsum = by_type.groupby(["state", "period"], as_index=False).txn_count.sum().rename(columns={"txn_count": "type_sum_count"})
    chk = chk.merge(tsum, on=["state", "period"], how="left")
    chk["district_vs_state_pct"] = 100 * (chk.txn_count / chk.state_txn_count - 1)
    chk["types_vs_state_pct"] = 100 * (chk.type_sum_count / chk.state_txn_count - 1)
    chk["amount_vs_state_pct"] = 100 * (chk.txn_amount_inr / chk.state_txn_amount_inr - 1)
    chk.to_csv(PROCESSED / "check_totals.csv", index=False)

    # Quality flags
    flags = []
    reg_s = reg.sort_values(KEY)
    for col in ["registered_users", "registered_merchants"]:
        prev = reg_s.groupby(["state", "district"])[col].shift(1)
        drop = reg_s[(reg_s[col] < prev * 0.9) & prev.notna()]
        for _, r in drop.iterrows():
            flags.append({"state": r.state, "district": r.district, "period": r.period, "issue": f"{col} fell more than 10% in a quarter",
                          "detail": f"{int(prev[r.name]):,} -> {int(r[col]):,} (life-to-date counts should not fall)"})
    t_s = txn.sort_values(KEY)
    prev = t_s.groupby(["state", "district"]).txn_count.shift(1)
    jump = t_s[(prev > 1e6) & ((t_s.txn_count / prev > 2) | (t_s.txn_count / prev < 0.5))]
    for _, r in jump.iterrows():
        flags.append({"state": r.state, "district": r.district, "period": r.period, "issue": "txn_count doubled or halved in one quarter",
                      "detail": f"{int(prev[r.name]):,} -> {int(r.txn_count):,}"})
    n_periods = txn.period.nunique()
    span = txn.groupby(["state", "district"]).period.agg(["nunique", "min", "max"]).reset_index()
    for _, r in span[span["nunique"] < n_periods].iterrows():
        flags.append({"state": r.state, "district": r.district, "period": f"{r['min']} to {r['max']}",
                      "issue": "district not present in every quarter", "detail": f"{r['nunique']} of {n_periods} quarters"})
    missing_reg = reg[reg.registered_merchants.isna()]
    flags.append({"state": "all", "district": "all", "period": f"{missing_reg.period.min()} to {missing_reg.period.max()}",
                  "issue": "registered_merchants missing", "detail": f"{len(missing_reg):,} district-quarters, all in the early years"})
    pd.DataFrame(flags).to_csv(PROCESSED / "quality_flags.csv", index=False)

    print(f"district_quarter_txn: {len(txn_out):,} rows, {txn.period.min()} to {txn.period.max()}, "
          f"{txn.groupby('period').district.nunique().iloc[-1]} districts in latest quarter")
    print(f"district_quarter_users: {len(reg):,} rows")
    print(f"state_quarter_txn_by_type: {len(by_type):,} rows, types {sorted(by_type.txn_type.unique())}")
    for c in ["district_vs_state_pct", "types_vs_state_pct", "amount_vs_state_pct"]:
        print(f"{c}: max abs diff {np.nanmax(np.abs(chk[c])):.6f}%  (rows missing: {chk[c].isna().sum()})")
    print(f"quality flags: {len(flags)}")


if __name__ == "__main__":
    main()
