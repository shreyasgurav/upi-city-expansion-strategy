"""Unit economics, market sizing and the 24-month city P&L.

Plain arithmetic, written so each line matches one Excel formula in model/UPI_City_Expansion_Model.xlsx.
tests/test_model_values.py checks the two against each other.

All money is in rupees, per merchant per month unless the name says otherwise.
"""
from __future__ import annotations

import math

import pandas as pd

from assumptions import EC6_RETAIL_SHARE, ESTAB_PER_1000, METRO, YEARS_SINCE_EC6


# ---------- per merchant ----------

def arpu(a: dict) -> float:
    """Monthly revenue per active merchant: rental + app + lending referral."""
    return a["rental"] + a["app_attach"] * a["app_price"] + a["loan_take_rate"] * a["avg_loan"] * a["referral_fee"] / 12


def variable_cost(a: dict) -> float:
    return a["sim_cloud"] + a["support"]


def contribution(a: dict) -> float:
    return arpu(a) - variable_cost(a)


def gross_margin(a: dict) -> float:
    return contribution(a) / arpu(a)


def upfront_cost(a: dict, cost_index: float = 1.0) -> float:
    """Cash out to sign one merchant: device + field sales cost, less the setup fee collected."""
    return a["device_cost"] + a["sales_cac"] * cost_index - a["setup_fee"]


def payback_simple(a: dict, cost_index: float = 1.0) -> float:
    """Months of contribution to earn back the upfront cost, ignoring churn."""
    return upfront_cost(a, cost_index) / contribution(a)


def payback_churn_adjusted(a: dict, cost_index: float = 1.0, churn: float | None = None,
                           cac: float | None = None) -> float:
    """Months until expected contribution (allowing for churn) covers the upfront cost.

    Expected contribution after n months = c * (1 - (1-churn)^n) / churn.
    Solve for n. If the merchant is expected to leave before paying back, return inf.
    """
    churn = a["churn"] if churn is None else churn
    aa = dict(a, sales_cac=a["sales_cac"] if cac is None else cac)
    up, c = upfront_cost(aa, cost_index), contribution(aa)
    x = 1 - up * churn / c
    if x <= 0:
        return math.inf
    return math.log(x) / math.log(1 - churn)


def ltv(a: dict) -> float:
    """Contribution over the first ltv_cap months, allowing for churn (no discounting)."""
    c, ch, n = contribution(a), a["churn"], a["ltv_cap"]
    return c * (1 - (1 - ch) ** n) / ch


def ltv_to_cac(a: dict, cost_index: float = 1.0) -> float:
    return ltv(a) / upfront_cost(a, cost_index)


def unit_table(a: dict, cost_index: float = 1.0) -> dict:
    return {"arpu": arpu(a), "variable_cost": variable_cost(a), "contribution": contribution(a),
            "gross_margin": gross_margin(a), "upfront_cost": upfront_cost(a, cost_index),
            "payback_simple_months": payback_simple(a, cost_index),
            "payback_months": payback_churn_adjusted(a, cost_index),
            "ltv_36m": ltv(a), "ltv_to_cac": ltv_to_cac(a, cost_index)}


# ---------- market sizing ----------

def retail_shops(urban_pop_2011: float, a: dict) -> float:
    """Top-down count of retail shops in the urban part of a city today.

    urban population (2011) x establishments per 1,000 people (EC 2013) x retail share,
    grown at `estab_growth` a year for the 13 years since the Economic Census.
    """
    return urban_pop_2011 * ESTAB_PER_1000 / 1000 * EC6_RETAIL_SHARE * (1 + a["estab_growth"]) ** YEARS_SINCE_EC6


def sizing(urban_pop_2011: float, a: dict) -> dict:
    tam = retail_shops(urban_pop_2011, a)
    sam = tam * a["serviceable"]
    som = sam * a["som_share"]
    yearly = 12 * arpu(a)
    return {"tam_shops": tam, "sam_shops": sam, "som_shops": som,
            "tam_revenue_yr": tam * yearly, "sam_revenue_yr": sam * yearly, "som_revenue_yr": som * yearly}


# ---------- city P&L ----------

def city_pnl(city: str, urban_pop_2011: float, a: dict, months: int = 24) -> pd.DataFrame:
    """Month-by-month cash for one city.

    Each month: shops left from last month (after churn) + new shops signed = active shops.
    New shops = what the sales team can sign, but never more than needed to reach the SOM
    (the number of active shops we can realistically hold). Once there, the team only replaces
    shops that leave. Returned devices are not reused (a cautious choice).
    """
    idx = a["metro_index"] if city in METRO else 1.0
    som = sizing(urban_pop_2011, a)["som_shops"]
    rows, active, cum = [], 0.0, 0.0
    for m in range(1, months + 1):
        reps = min(a["reps_start"] + a["reps_add"] * (m - 1), a["reps_max"])
        ramp = min(1.0, m / 3)                       # new reps take about 3 months to reach full speed
        capacity = reps * a["rep_productivity"] * ramp
        kept = active * (1 - a["churn"])
        new = max(0.0, min(capacity, som - kept))
        active = kept + new
        revenue = active * arpu(a) + new * a["setup_fee"]
        var_cost = active * variable_cost(a)
        acquisition = new * (a["device_cost"] + a["sales_cac"] * idx)
        fixed = a["city_fixed"] * idx + (a["launch_cost"] if m == 1 else 0)
        operating = active * contribution(a) - a["city_fixed"] * idx   # before growth spend and launch cost
        net = revenue - var_cost - acquisition - fixed
        cum += net
        rows.append({"city": city, "month": m, "reps": reps, "new_merchants": new, "active_merchants": active,
                     "revenue": revenue, "variable_cost": var_cost, "acquisition_cost": acquisition,
                     "fixed_cost": fixed, "operating_profit": operating, "net_cash": net, "cumulative_cash": cum})
    return pd.DataFrame(rows)


def pnl_summary(p: pd.DataFrame) -> dict:
    """Operating breakeven month and the money a city needs.

    Operating breakeven: the first month from which contribution from active merchants covers the
    city's fixed cost every month. Spend on signing new shops is growth investment and is left out
    here; it shows up in net cash and peak cash need instead. None = not within the horizon.
    """
    breakeven = first_month_from_which(p, p.operating_profit >= 0)
    return {"city": p.city.iloc[0], "active_m24": p.active_merchants.iloc[-1],
            "revenue_m24": p.revenue.iloc[-1], "operating_profit_m24": p.operating_profit.iloc[-1],
            "net_cash_m24": p.net_cash.iloc[-1],
            "cumulative_cash_m24": p.cumulative_cash.iloc[-1], "peak_cash_need": -p.cumulative_cash.min(),
            "breakeven_month": breakeven}


def first_month_from_which(p: pd.DataFrame, ok: pd.Series):
    for i in range(len(p)):
        if ok.iloc[i:].all():
            return int(p.month.iloc[i])
    return None


def breakeven_merchants(a: dict, city: str) -> float:
    """Active merchants needed for contribution to cover the city's fixed cost."""
    idx = a["metro_index"] if city in METRO else 1.0
    return a["city_fixed"] * idx / contribution(a)
