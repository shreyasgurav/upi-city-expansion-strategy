"""Step 6: backtest and forecast quarterly PhonePe transactions for each candidate city and India.

Writes to data/processed/:
    forecast_backtest.csv   MAPE of Holt-Winters, naive and seasonal naive on the last 4 quarters
    forecast_holdout.csv    actual vs each method, quarter by quarter
    forecast_next4.csv      next 4 quarters with 80% and 95% intervals (Holt-Winters fitted on all data)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from config import CANDIDATES, FORECAST_START, HOLDOUT_QUARTERS, PROCESSED  # noqa: E402
from forecast import backtest, ets_forecast  # noqa: E402


def series_for(cq: pd.DataFrame, nat: pd.DataFrame):
    yield "India", nat.set_index("period")["total"]
    for city in CANDIDATES:
        yield city, cq[cq.city == city].set_index("period")["txn_count"]


def main():
    cq = pd.read_csv(PROCESSED / "city_quarter.csv")
    nat = pd.read_csv(PROCESSED / "national_quarter.csv")
    bt_rows, hold_rows, fc_rows = [], [], []
    for name, s in series_for(cq, nat):
        s = s[s.index >= FORECAST_START].sort_index()
        b = backtest(s, HOLDOUT_QUARTERS)
        bt_rows.append({"series": name, "train_from": s.index[0], "train_to": s.index[-HOLDOUT_QUARTERS - 1],
                        "holdout": f"{s.index[-HOLDOUT_QUARTERS]} to {s.index[-1]}",
                        **{f"mape_{k}": v for k, v in b["mape"].items()}, "best": b["best"],
                        "pi95_coverage": b["pi95_coverage"]})
        for i, period in enumerate(b["test"].index):
            hold_rows.append({"series": name, "period": period, "actual": b["test"].iloc[i],
                              **{k: v[i] for k, v in b["preds"].items()},
                              "hw_lo95": b["hw"]["lo95"].iloc[i], "hw_hi95": b["hw"]["hi95"].iloc[i]})
        f = ets_forecast(s, 4)
        f.insert(0, "series", name)
        fc_rows.append(f.rename_axis("period").reset_index())
    bt = pd.DataFrame(bt_rows)
    bt.to_csv(PROCESSED / "forecast_backtest.csv", index=False)
    pd.DataFrame(hold_rows).to_csv(PROCESSED / "forecast_holdout.csv", index=False)
    fc = pd.concat(fc_rows)
    fc.to_csv(PROCESSED / "forecast_next4.csv", index=False)
    with pd.option_context("display.width", 220, "display.float_format", "{:,.2f}".format):
        print(bt.to_string(index=False))
        wins = (bt.best == "holt_winters").sum()
        print(f"\nHolt-Winters best on {wins} of {len(bt)} series")
        print(fc[fc.series.isin(["India", "Hyderabad", "Surat", "Ahmedabad"])].to_string(index=False))


if __name__ == "__main__":
    main()
