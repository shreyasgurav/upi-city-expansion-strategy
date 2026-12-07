"""Every input to the money side of the model, in one place, with base / bull / bear values.

type:
  FACT        taken from a published source (link in docs/assumptions_and_sources.md)
  DERIVED     worked out from facts, with the working shown
  ASSUMPTION  our own estimate. Change it if you know better. Confidence says how sure we are.

The Excel model's Assumptions sheet is written from this list, so the two never drift apart.
"""
from __future__ import annotations

SCENARIOS = ["Base", "Bull", "Bear"]

# Facts used to derive shop counts (Sixth Economic Census 2013, Census 2011)
EC6_ESTABLISHMENTS = 58_500_000          # FACT: 58.5 million establishments (MoSPI, 6th EC highlights)
EC6_RETAIL_SHARE = 0.3541                # FACT: retail trade 35.41% of non-agricultural establishments
INDIA_POP_2011 = 1_210_854_977           # FACT: Census 2011 total population
EC_GROWTH_2005_2013 = 0.4179             # FACT: establishments grew 41.79% from EC 2005 to EC 2013
ESTAB_PER_1000 = 1000 * EC6_ESTABLISHMENTS / INDIA_POP_2011  # DERIVED: about 48.3 per 1,000 people
EC_CAGR_2005_2013 = (1 + EC_GROWTH_2005_2013) ** (1 / 8) - 1  # DERIVED: about 4.46% a year
YEARS_SINCE_EC6 = 13                     # 2013 to 2026

# id, key, label, unit, base, bull, bear, type, confidence, note
ROWS = [
    # Revenue per merchant
    ("A01", "rental", "Soundbox rental per month", "INR", 99, 119, 79, "ASSUMPTION", "Medium",
     "Priced under PhonePe's Rs 125 monthly plan and Paytm's reported Rs 125 average rental"),
    ("A02", "setup_fee", "One-time setup fee", "INR", 199, 249, 0, "ASSUMPTION", "Medium",
     "PhonePe charges Rs 318 setup on its monthly plan; bear case waives the fee to win shops"),
    ("A03", "app_price", "Merchant app subscription per month", "INR", 149, 149, 149, "ASSUMPTION", "Low",
     "Stock, credit (udhaar) book and GST bills; no public benchmark found"),
    ("A04", "app_attach", "Share of merchants who also pay for the app", "%", 0.15, 0.25, 0.08, "ASSUMPTION", "Low",
     "Untested; the biggest unknown on the revenue side"),
    ("A05", "loan_take_rate", "Share of active merchants who take a loan in a year", "%", 0.04, 0.06, 0.02, "ASSUMPTION", "Low",
     "Loans come from an NBFC partner; we only earn a referral fee"),
    ("A06", "avg_loan", "Average loan size", "INR", 50_000, 60_000, 40_000, "ASSUMPTION", "Low",
     "Small working-capital loan for a kirana"),
    ("A07", "referral_fee", "Referral fee paid by the lender", "%", 0.020, 0.025, 0.015, "ASSUMPTION", "Low",
     "Share of the loan amount"),
    # Cost per merchant
    ("A08", "device_cost", "Soundbox hardware cost (4G, landed)", "INR", 1_000, 900, 1_200, "ASSUMPTION", "Low",
     "No public bill of materials; check with two device makers before launch"),
    ("A09", "sales_cac", "Field sales cost per merchant signed", "INR", 700, 550, 950, "ASSUMPTION", "Medium",
     "Rep salary and incentive divided by shops signed; check against Mumbai and Pune numbers"),
    ("A10", "sim_cloud", "SIM, data and cloud cost per merchant per month", "INR", 20, 18, 25, "ASSUMPTION", "Medium", ""),
    ("A11", "support", "Support and repairs per merchant per month", "INR", 10, 8, 15, "ASSUMPTION", "Medium", ""),
    ("A12", "churn", "Monthly churn (merchants who return the device)", "%", 0.025, 0.0175, 0.04, "ASSUMPTION", "Medium",
     "2.5% a month is about 26% a year"),
    ("A13", "ltv_cap", "LTV cap", "months", 36, 36, 36, "ASSUMPTION", "High",
     "We do not count value beyond 3 years"),
    # City roll-out
    ("A14", "city_fixed", "City fixed cost per month (manager, ops, office, local marketing)", "INR", 250_000, 225_000, 300_000,
     "ASSUMPTION", "Medium", "Before the metro cost index"),
    ("A15", "launch_cost", "One-time launch cost per city", "INR", 500_000, 400_000, 700_000, "ASSUMPTION", "Medium",
     "Hiring, set-up, first marketing"),
    ("A16", "reps_start", "Sales reps in month 1", "reps", 4, 4, 4, "ASSUMPTION", "High", "Plan, not estimate"),
    ("A17", "reps_add", "Reps added per month", "reps", 2, 2, 2, "ASSUMPTION", "High", "Plan, not estimate"),
    ("A18", "reps_max", "Most reps per city", "reps", 15, 15, 15, "ASSUMPTION", "High", "Plan, not estimate"),
    ("A19", "rep_productivity", "Shops signed per rep per month", "shops", 60, 70, 45, "ASSUMPTION", "Medium",
     "About 2 to 3 a working day"),
    ("A20", "metro_index", "Cost index for Bengaluru, Hyderabad, Chennai", "x", 1.2, 1.15, 1.3, "ASSUMPTION", "Low",
     "Higher salaries and rent; applied to fixed cost and sales cost"),
    # Market sizing
    ("A21", "estab_growth", "Yearly growth in establishments since 2013", "%", 0.030, round(EC_CAGR_2005_2013, 4), 0.015,
     "ASSUMPTION", "Low", "Bull uses the 2005 to 2013 pace (4.46% a year); the 7th Economic Census results are not public"),
    ("A22", "serviceable", "Share of retail shops that fit a soundbox (small, fixed, takes UPI)", "%", 0.80, 0.85, 0.70,
     "ASSUMPTION", "Medium", "Leaves out big-format stores and shops with no fixed counter"),
    ("A23", "som_share", "Share of serviceable shops we sign within 24 months", "%", 0.05, 0.08, 0.03,
     "ASSUMPTION", "Low", "Incumbents (Paytm, PhonePe) already have many shops"),
]

KEYS = [r[1] for r in ROWS]
METRO = {"Bengaluru", "Hyderabad", "Chennai"}


def scenario(name: str = "Base") -> dict:
    """{key: value} for one scenario."""
    i = 4 + SCENARIOS.index(name)
    return {r[1]: r[i] for r in ROWS}


def rows_as_dicts() -> list[dict]:
    return [dict(zip(["id", "key", "item", "unit", "base", "bull", "bear", "type", "confidence", "note"], r)) for r in ROWS]
