# Methodology

How each number in the answer was produced, in the order the pipeline runs (`make all`). Code is in `src/`, run scripts are in `scripts/`.

## 1. Data

- **PhonePe Pulse**, cloned at a pinned commit (`scripts/get_data.sh`), parsed by `src/pulse_parser.py` into three tidy tables. Checks are in `docs/data_quality.md`.
- **Census 2011** population and urban share for each candidate city, read from the Wikipedia district pages and saved with their revision IDs.
- **Sixth Economic Census (2013)** for shops per person and the retail share.
- **geoBoundaries** district shapes for the map.

## 2. City metrics (`src/metrics.py`)

All measured on the latest four quarters (2025 Q4 to 2026 Q3), so a single odd quarter or season does not drive the result.

| Metric | Definition |
|---|---|
| Transactions, last 4 quarters | Sum over the city's districts |
| YoY growth | Last 4 quarters / the 4 quarters before, minus 1 |
| 3-year CAGR | (Last 4 quarters / the same 4 quarters 3 years earlier) ^ (1/3), minus 1 |
| Average transaction value | Amount / count, last 4 quarters |
| Transactions per user per quarter | Last 4 quarters' transactions / 4 / registered users |
| Merchants per 1,000 people | Registered PhonePe merchants / Census 2011 population x 1,000 |
| Estimated merchant transactions | City transactions x the state's merchant ("Retail") share |

App opens are not in this Pulse release, so engagement is transactions per user.

## 3. Scorecard (`src/scorecard.py`)

Five pillars, each scaled 0 to 100 across the ten candidates (min-max scaling):

| Pillar | Weight | Measure | Higher is |
|---|---:|---|---|
| Size | 30% | Average of scaled urban population and scaled PhonePe merchant count | better |
| Growth | 25% | YoY transaction growth | better |
| Engagement | 15% | Transactions per user per quarter | better |
| Ease of operations | 15% | My 1 to 5 judgement, scaled as 100 x (score - 1) / 4 | better |
| Competition | 15% | PhonePe merchants per 1,000 people | worse (more means more shops already have a QR and probably a soundbox) |

**Why size is not just transactions.** Transaction counts mostly show where PhonePe is strong. Bengaluru and Hyderabad have about 10 times Surat's PhonePe transactions with less than twice its urban population. Mixing Census population with the merchant count gives a fairer size measure.

**Weight test.** The scorecard is rerun with six weight sets (default, equal, size heavy, growth heavy, ease of operations at zero, ease of operations heavy). Results are in `scorecard_weight_check.csv` (score only) and `picks_weight_check.csv` (after the P&L test below).

Min-max scaling has a known weakness: one extreme city can squash the others together, and a score of 0 means "lowest of these ten", not "bad". With ten cities that is acceptable, and the weight test shows the top picks do not depend on it.

## 4. Market sizing (`src/unit_economics.py: sizing`)

Top down, per city:

```
TAM shops = urban population x 48.3 establishments per 1,000 people x 35.41% retail x (1 + growth) ^ 13 years
SAM shops = TAM x share that fits a soundbox (80%)
SOM shops = SAM x share we can win in 24 months (5%)
Revenue   = shops x ARPU x 12
```

**Cross-check against Pulse.** PhonePe's registered merchant count is 2.3 to 9.5 times the TAM shop count, depending on the city. The gap is expected: Pulse counts every merchant ever registered (including hawkers, service providers and inactive accounts), while TAM counts only fixed retail shops from the 2013 census. So the top-down TAM is a floor, not a ceiling. It is still the right base for a soundbox, which needs a fixed counter. Most of the extra Pulse merchants already have a QR from PhonePe, so they are competition rather than open market.

## 5. Unit economics (`src/unit_economics.py`)

Per shop, per month:

```
ARPU          = rental + app take-up x app price + loan take-up x loan size x referral fee / 12
Contribution  = ARPU - (SIM and cloud + support)
Up-front cost = device + sales cost x city cost index - setup fee        (this is the "CAC")
Payback       = ln(1 - up-front x churn / contribution) / ln(1 - churn)   months, allowing for churn
LTV           = contribution x (1 - (1 - churn) ^ 36) / churn             capped at 36 months
```

If up-front x churn is more than contribution, the shop never pays back and payback is shown as "Never".

## 6. City P&L (24 months)

Month by month, for each city:

- Reps start at 4, add 2 a month, up to 15. Productivity ramps up over the first 3 months of a launch.
- Shops signed = the smaller of sales capacity and the gap to the SOM target, after churn. So once a city reaches its SOM it only replaces shops that leave.
- Revenue = active shops x ARPU + new shops x setup fee.
- Operating profit = active shops x contribution - city fixed cost. This is what "covers its running costs by month 6" refers to.
- Net cash = operating profit - device and sales cost of new shops - launch cost in month 1.

A city counts as able to pay for a team if its SOM is at least the number of active shops needed to cover the fixed cost (2,640 outside metros, 3,168 in metros, Base case).

**The pick rule:** the three highest-scoring cities that pass that test.

## 7. Scenarios and sensitivity

- **Base, Bull, Bear**: every assumption has three values (`docs/assumptions_and_sources.md`). In Excel, the `Scenario_Switch` sheet has a dropdown that switches every formula at once.
- **Tornado**: five inputs moved one at a time from their Bear to their Bull value, with everything else at Base. The bar length is the change in LTV/CAC.
- **Two-way table**: payback months for sales cost from ₹400 to ₹1,150 and churn from 1% to 5% a month.

## 8. Forecast (`src/forecast.py`)

Quarterly PhonePe transaction counts for India and each candidate city, 2021 Q1 onward (earlier quarters are distorted by the 2020 lockdown).

- **Model:** Holt-Winters (statsmodels ETS) on log values, with additive error, a damped additive trend and additive seasonality over 4 quarters. Log values make the seasonal pattern proportional to the level, and the damped trend stops the forecast from assuming 30% growth forever.
- **Backtest:** train on 2021 Q1 to 2025 Q3, forecast 2025 Q4 to 2026 Q3, and compare with what happened. Baselines: naive (repeat the last quarter) and seasonal naive (repeat the same quarter last year).
- **Result:** Holt-Winters has the lowest error in 10 of 11 series. For India its MAPE is 3.7%, against 11.8% for naive and 18.9% for seasonal naive. It loses in Jaipur (11.4% against 6.2% for naive), where growth slowed sharply in the holdout year. 95% intervals covered the actual value in all four holdout quarters for 9 of 11 series, but only 3 of 4 in Surat and 2 of 4 in Jaipur.
- **Use:** context only. The forecast shows that growth is slowing but still positive in every candidate city. It does not drive the P&L, because the P&L depends on how many shops we sign, not on total UPI volume.

## 9. Excel model

`scripts/build_excel.py` writes `model/UPI_City_Expansion_Model.xlsx` with real formulas (no pasted results). Blue text = inputs, black = formulas, green = links to another sheet. The `Checks` sheet runs 12 checks: weights add up to 100%, SOM never above SAM and SAM never above TAM, active shops never above SOM, Pulse districts add up to state totals, and Excel results match the Python results for ARPU, LTV/CAC, scorecard totals and forecast error. `scripts/recalc_excel.py` recalculates it in LibreOffice, and `tests/test_model_values.py` checks the Excel results against the Python model.
