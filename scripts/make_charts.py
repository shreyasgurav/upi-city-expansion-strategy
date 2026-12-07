"""Step 8: static charts for the README, memo and deck. Reads data/processed/ only."""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from charts import BLUE, GREY, INK, INK2, LIGHT, ORANGE, SERIES, lakh, save, style  # noqa: E402
from config import PROCESSED, WEIGHTS  # noqa: E402

P = PROCESSED
PULSE = "PhonePe Pulse (CDLA-Permissive-2.0), data to Q3 2026"
PILLAR_LABEL = {"size": "Size", "growth": "Growth", "engagement": "Engagement", "competition": "Competition (fewer is better)",
                "ops_ease": "Ease of operations"}


def picks():
    d = pd.read_csv(P / "decision.csv")
    return d[d.pick].sort_values("rank").city.tolist()


def scorecard():
    s = pd.read_csv(P / "scorecard.csv").sort_values("total_score")
    d = pd.read_csv(P / "decision.csv").set_index("city")
    pk = picks()
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    y = np.arange(len(s))
    left = np.zeros(len(s))
    for i, p in enumerate(["size", "growth", "engagement", "competition", "ops_ease"]):
        w = WEIGHTS[p] * s[f"score_{p}"].to_numpy()
        ax.barh(y, w, left=left, color=SERIES[i], height=0.62, label=f"{PILLAR_LABEL[p]} ({WEIGHTS[p]:.0%})",
                edgecolor="white", linewidth=1.5)
        left += w
    for yi, (_, r) in zip(y, s.iterrows()):
        ok = bool(d.loc[r.city, "viable_base"])
        tag = "  PICK" if r.city in pk else ("  too small to cover a city team" if not ok else "")
        ax.text(r.total_score + 0.8, yi, f"{r.total_score:.1f}{tag}", va="center", fontsize=9,
                fontweight="bold" if r.city in pk else "normal", color=INK if (r.city in pk or not ok) else INK2)
    ax.set_yticks(y, [f"{c}  (#{int(r)})" for c, r in zip(s.city, s["rank"])])
    for lab in ax.get_yticklabels():
        if lab.get_text().split("  ")[0] in pk:
            lab.set_fontweight("bold")
    ax.set_xlim(0, 88)
    ax.set_xlabel("Weighted score (0 to 100)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=8.5, ncol=1)
    ax.set_title("Hyderabad, Surat and Ahmedabad: top scores among cities that can cover their costs")
    save(fig, "scorecard", PULSE + "; Census 2011; ops ease is judgement. Base-case P&L decides 'too small'.")


def growth_vs_size():
    m = pd.read_csv(P / "city_metrics.csv")
    m = m[m.is_candidate]
    pk = picks()
    fig, ax = plt.subplots(figsize=(9, 5))
    for _, r in m.iterrows():
        c = BLUE if r.city in pk else GREY
        ax.scatter(r.urban_pop_2011 / 1e6, r.txn_yoy, s=r.registered_merchants / 2500, color=c, alpha=0.85,
                   edgecolor="white", linewidth=2, zorder=3)
        off = {"Lucknow": (9, 7), "Nashik": (-12, 9)}.get(r.city, (9, 4))
        ax.annotate(r.city, (r.urban_pop_2011 / 1e6, r.txn_yoy), xytext=off, textcoords="offset points",
                    ha="right" if r.city == "Nashik" else "left",
                    fontsize=9.5, color=INK if r.city in pk else INK2, fontweight="bold" if r.city in pk else "normal")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_xlabel("Urban population, Census 2011 (million)")
    ax.set_ylabel("PhonePe transactions, last 4 quarters vs the 4 before")
    ax.set_ylim(0.12, 0.31)
    ax.set_yticks(np.arange(0.12, 0.31, 0.03))
    ax.set_xlim(1.5, 9.8)
    ax.text(0.99, 0.02, "Bubble size = registered PhonePe merchants", transform=ax.transAxes, ha="right", fontsize=8.5, color=INK2)
    ax.set_title("Surat and Ahmedabad grow fast; Bengaluru and Chennai are big but slower")
    save(fig, "growth_vs_size", PULSE + "; Census 2011 via Wikipedia.")


def unit_economics():
    u = pd.read_csv(P / "unit_economics.csv")
    u = u[u.cost == "non-metro"].set_index("scenario").loc[["Bear", "Base", "Bull"]]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    cols = [GREY, BLUE, ORANGE]
    ax = axes[0]
    ax.bar(u.index, u.ltv_to_cac, color=cols, width=0.55)
    for i, v in enumerate(u.ltv_to_cac):
        ax.text(i, v + 0.06, f"{v:.2f}x", ha="center", fontweight="bold")
    ax.axhline(1, color=INK2, lw=1, ls="--")
    ax.axhline(3, color=INK2, lw=1, ls=":")
    ax.text(-0.45, 1.05, "1x: loses money", fontsize=8, color=INK2, ha="left")
    ax.text(-0.45, 3.05, "3x: healthy", fontsize=8, color=INK2, ha="left")
    ax.set_ylim(0, 3.6)
    ax.set_title("LTV / CAC (36-month cap)", fontsize=11)
    ax.grid(axis="x", visible=False)
    ax = axes[1]
    pb = u.payback_months.replace(np.inf, np.nan)
    ax.bar(u.index, pb.fillna(0), color=cols, width=0.55)
    for i, v in enumerate(pb):
        ax.text(i, (0 if np.isnan(v) else v) + 0.8, "never" if np.isnan(v) else f"{v:.0f} months", ha="center", fontweight="bold")
    ax.set_ylim(0, 30)
    ax.set_title("Months to earn back the cost of a shop", fontsize=11)
    ax.grid(axis="x", visible=False)
    fig.suptitle("The Base case works, but only just: each shop pays back in about 20 months", x=0.01, ha="left",
                 fontsize=12, fontweight="bold")
    save(fig, "unit_economics", "Model assumptions (docs/assumptions_and_sources.md). Non-metro costs; payback allows for churn.")


def tornado():
    t = pd.read_csv(P / "tornado.csv").sort_values("swing")
    base = t.ltv_cac_base.iloc[0]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    y = np.arange(len(t))
    ax.barh(y, t.ltv_cac_at_bear - base, left=base, color=GREY, height=0.55, label="Input at its bear value")
    ax.barh(y, t.ltv_cac_at_bull - base, left=base, color=BLUE, height=0.55, label="Input at its bull value")
    for yi, (_, r) in zip(y, t.iterrows()):
        unit = "" if r.key in ("churn", "app_attach") else "₹"
        fmt = (lambda v: f"{v:.1%}") if r.key in ("churn", "app_attach") else (lambda v: f"{unit}{v:,.0f}")
        ax.text(r.ltv_cac_at_bear - 0.02, yi, f"{r.ltv_cac_at_bear:.2f}x  ({fmt(r.bear_value)})", ha="right", va="center", fontsize=8.5)
        ax.text(r.ltv_cac_at_bull + 0.02, yi, f"{r.ltv_cac_at_bull:.2f}x  ({fmt(r.bull_value)})", ha="left", va="center", fontsize=8.5)
    ax.axvline(base, color=INK, lw=1)
    ax.set_yticks(y, t.input.str.replace(" (merchants who return the device)", "").str.replace(" (4G, landed)", ""))
    ax.set_xlim(0.85, 2.6)
    ax.set_xlabel(f"LTV / CAC (Base = {base:.2f}x)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title("Price is the biggest lever, then churn and app take-up")
    save(fig, "tornado", "Model; one input moved at a time to its bear or bull value, the rest at Base.")


def payback_grid():
    g = pd.read_csv(P / "twoway_cac_churn.csv").set_index("sales_cac")
    vals = g.to_numpy(dtype=float)
    fig, ax = plt.subplots(figsize=(8.5, 3.9))
    shown = np.where(np.isinf(vals), 60, np.minimum(vals, 60))
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("pb", ["#e8f2fd", "#84b9f3", "#1757ac"])
    ax.imshow(shown, cmap=cmap, aspect="auto", vmin=10, vmax=45)
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            v = vals[i, j]
            txt = "never" if np.isinf(v) else f"{v:.0f}"
            ax.text(j, i, txt, ha="center", va="center", fontsize=9.5,
                    color="white" if shown[i, j] > 28 else INK, fontweight="bold" if (i == 2 and j == 3) else "normal")
    ax.set_xticks(range(vals.shape[1]), [c.replace("churn_", "") for c in g.columns])
    ax.set_xticklabels([f"{float(c.replace('churn_', '')):.1%}" for c in g.columns])
    ax.set_yticks(range(len(g)), [f"₹{c:,}" for c in g.index])
    ax.set_xlabel("Monthly churn")
    ax.set_ylabel("Field sales cost per shop")
    ax.grid(False)
    ax.add_patch(plt.Rectangle((2.5, 1.5), 1, 1, fill=False, ec=ORANGE, lw=2.5))
    ax.set_title("Months to pay back a shop: at 4% churn it takes over two years even at today's sales cost")
    save(fig, "payback_grid", "Model; other inputs at Base (device ₹1,000, setup fee ₹199). Orange box = Base case.")


def city_cash():
    p = pd.read_csv(P / "city_pnl_monthly.csv")
    p = p[p.scenario == "Base"]
    pk = picks()
    fig, ax = plt.subplots(figsize=(9, 4.4))
    for c in p.city.unique():
        if c in pk:
            continue
        g = p[p.city == c]
        ax.plot(g.month, g.cumulative_cash / 1e5, color=LIGHT, lw=1.2, zorder=1)
    for i, c in enumerate(pk):
        g = p[p.city == c]
        ax.plot(g.month, g.cumulative_cash / 1e5, color=SERIES[i], lw=2.2, zorder=3)
        ax.annotate(f"{c}: ₹{-g.cumulative_cash.iloc[-1] / 1e5:,.0f} lakh still to earn back", (24, g.cumulative_cash.iloc[-1] / 1e5),
                    xytext=(6, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xlim(1, 34)
    ax.set_xticks([1, 6, 12, 18, 24])
    ax.set_xlabel("Month after launch")
    ax.set_ylabel("Cumulative cash (₹ lakh)")
    ax.text(14, -12, "Grey lines: the other 7 candidates", fontsize=8.5, color=INK2)
    ax.set_title("Base case: each city covers its running costs by month 7, but the cash put in is not back by month 24")
    save(fig, "city_cash", "Model, Base case. Includes launch cost, devices, field sales and city fixed costs.")


def forecast():
    cq = pd.read_csv(P / "city_quarter.csv")
    nat = pd.read_csv(P / "national_quarter.csv").rename(columns={"total": "txn_count"})
    nat["city"] = "India"
    fc = pd.read_csv(P / "forecast_next4.csv")
    ho = pd.read_csv(P / "forecast_holdout.csv")
    bt = pd.read_csv(P / "forecast_backtest.csv").set_index("series")
    series = ["India"] + picks()
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.6))
    for ax, s in zip(axes.flat, series):
        h = (nat if s == "India" else cq[cq.city == s])
        h = h[h.period >= "2021Q1"]
        x = np.arange(len(h))
        ax.plot(x, h.txn_count / 1e7, color=INK, lw=1.6, label="Actual")
        g = ho[ho.series == s]
        xh = x[-4:]
        ax.plot(xh, g.holt_winters / 1e7, color=BLUE, lw=1.6, ls="--", label="Backtest forecast (Holt-Winters)")
        ax.plot(xh, g.naive / 1e7, color=GREY, lw=1.2, ls=":", label="Naive")
        f = fc[fc.series == s]
        xf = np.arange(len(h), len(h) + 4)
        ax.fill_between(xf, f.lo95 / 1e7, f.hi95 / 1e7, color=BLUE, alpha=0.15, lw=0, label="95% interval")
        ax.plot(xf, f.forecast / 1e7, color=BLUE, lw=2.2, label="Forecast")
        ticks = [i for i, p in enumerate(list(h.period) + list(f.period)) if p.endswith("Q1")]
        ax.set_xticks(ticks, [(list(h.period) + list(f.period))[i][:4] for i in ticks])
        growth = f.forecast.iloc[-1] / h.txn_count.iloc[-1] - 1
        ax.set_title(f"{s}: next 4 quarters {growth:+.0%}\n(backtest MAPE {bt.loc[s, 'mape_holt_winters']:.1f}%, naive {bt.loc[s, 'mape_naive']:.1f}%)",
                     fontsize=9.5)
        ax.set_ylabel("crore per quarter", fontsize=8.5)
    axes[0, 0].legend(fontsize=7.5, loc="upper left")
    fig.suptitle("Holt-Winters beat the naive methods on the 4 held-out quarters; growth keeps going next year",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    save(fig, "forecast", PULSE + ". Fitted on 2021Q1 to 2025Q3 for the backtest, on all data for the forecast.")


def national_mix():
    n = pd.read_csv(P / "national_quarter.csv")
    n = n[n.period >= "2019Q1"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    x = np.arange(len(n))
    bottom = np.zeros(len(n))
    for col, c in [("Retail", BLUE), ("P2P", ORANGE), ("Utility", GREY)]:
        ax.bar(x, n[col] / 1e9, bottom=bottom, color=c, width=0.8, label=col if col != "Retail" else "Retail (payments to merchants)",
               edgecolor="white", linewidth=0.5)
        bottom += n[col].to_numpy() / 1e9
    ticks = [i for i, p in enumerate(n.period) if p.endswith("Q1")]
    ax.set_xticks(ticks, [n.period.iloc[i][:4] for i in ticks])
    ax.set_ylabel("Billion transactions per quarter")
    last = n.iloc[-1]
    ax.text(len(n) - 1, bottom[-1] + 0.6, f"Retail {last.retail_share:.0%}", ha="right", fontsize=9, color=INK)
    first = n.iloc[0]
    ax.text(0, bottom[0] + 0.6, f"Retail {first.retail_share:.0%}", ha="left", fontsize=9, color=INK)
    ax.legend(loc="upper left", fontsize=8.5)
    ax.grid(axis="x", visible=False)
    ax.set_title("Payments to merchants are now almost two in three PhonePe transactions")
    save(fig, "national_mix", PULSE + ". All of India.")


def main():
    style()
    scorecard()
    growth_vs_size()
    unit_economics()
    tornado()
    payback_grid()
    city_cash()
    forecast()
    national_mix()
    print("charts saved to reports/images/")


if __name__ == "__main__":
    main()
