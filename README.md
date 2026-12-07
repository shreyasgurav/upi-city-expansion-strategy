# Which 3 cities should a UPI soundbox startup open next?

A market-entry case study built on PhonePe Pulse data. The company is fictional: a seed-stage Mumbai startup that rents payment soundboxes to small shops and sells a merchant app. It is live in Mumbai and Pune and has to pick three new cities for the next 12 months.

**Live page with the district map:** https://shreyasgurav.github.io/upi-city-expansion-strategy/

![Scorecard](reports/images/scorecard.png)

## The answer

**Open Surat, then Ahmedabad, then Hyderabad, and approve only Surat for now.**

- I scored 10 candidate cities on size, growth, engagement, competition and ease of operations, then kept only the cities whose 24-month P&L can pay for a local team. Hyderabad, Surat and Ahmedabad come out on top. Nashik scored third but is too small to cover a city team.
- The pick holds under 6 different weight sets: Hyderabad makes the top three in all of them, and Surat and Ahmedabad in five.
- The catch: each shop brings in about ₹125 a month and costs ₹1,501 to sign and equip. It takes about 20 months to earn that back, and LTV/CAC is only 1.51x. A city covers its running costs by month 6 or 7, but the money put in is not back within 24 months.
- In the Bear case no city covers its costs at all. That does not change which cities rank highest, but it changes the answer to "do not expand yet". So Surat goes first as a 90-day test with four kill criteria (churn, sales cost, shops signed, app take-up).

Full reasoning in the [memo](docs/memo.md).

## What is in the repo

| Output | Where |
|---|---|
| One-page decision memo | [docs/memo.md](docs/memo.md) |
| Excel model, 12 sheets, live formulas, scenario dropdown | [model/UPI_City_Expansion_Model.xlsx](model/UPI_City_Expansion_Model.xlsx) |
| 6-slide deck plus appendix, with speaker notes | [deck/UPI_City_Expansion.pptx](deck/UPI_City_Expansion.pptx), [outline](deck/deck_outline.md) |
| Interactive page: district map, city table, charts | [reports/index.html](reports/index.html) |
| Every assumption with its source and confidence | [docs/assumptions_and_sources.md](docs/assumptions_and_sources.md) |
| How the data was checked | [docs/data_quality.md](docs/data_quality.md) |
| Why these 10 cities, and the district mapping | [docs/candidate_cities.md](docs/candidate_cities.md) |
| How each number was produced | [docs/methodology.md](docs/methodology.md) |

## What I did

1. **Read the raw Pulse data first.** The folder layout is different from older tutorials, and app opens are no longer in it. I parsed district transactions, registered users and merchants, and state transactions by type, then checked that districts add up to Pulse's own state totals (largest gap: 0.000000%).
2. **Built city metrics**: growth, 3-year CAGR, average transaction value, transactions per user, merchants per 1,000 people.
3. **Scored 10 cities** with adjustable weights, and tested six weight sets.
4. **Sized each market** top down (Census and Economic Census shop counts) and cross-checked against Pulse merchant counts.
5. **Built the unit economics and a 24-month P&L for each city**, with Base, Bull and Bear values for all 23 inputs, a tornado chart and a CAC x churn payback table.
6. **Forecast** each city's transactions with Holt-Winters, after a backtest on the last 4 quarters against naive and seasonal naive baselines. It wins in 10 of 11 series and loses in Jaipur.
7. **Rebuilt the model in Excel with live formulas** and a test that checks the Excel results against Python.

![Unit economics](reports/images/unit_economics.png)
![Tornado](reports/images/tornado.png)

## Run it yourself

Needs Python 3.12, [uv](https://docs.astral.sh/uv/) and, for the Excel recalculation, LibreOffice.

```bash
make setup     # virtual env and pinned packages
make data      # clone PhonePe Pulse at the pinned commit (about 50 MB)
make all       # tables, scorecard, model, forecast, Excel, charts, site, deck, tests
```

To try different cities, edit `CANDIDATES` in `src/config.py`. To change an assumption, edit `src/assumptions.py`, or change the blue cells in the Excel `Assumptions` sheet and pick a scenario on `Scenario_Switch`.

```
src/        parsing, metrics, scorecard, unit economics, forecast
scripts/    one script per pipeline step
tests/      parser, scorecard, unit economics, forecast, Excel vs Python
data/       external inputs and processed CSVs (raw Pulse is downloaded)
model/      Excel model
reports/    index.html and PNG charts
deck/       PowerPoint and outline
docs/       memo, methodology, assumptions, data quality
```

## Limits

- **PhonePe only.** Pulse covers about 45% of UPI volume. Levels mix real activity with PhonePe's share in each state, which is why growth gets its own pillar and size uses Census population as well.
- **My estimates.** Prices, churn, sales cost and app take-up are my estimates for a company with no data outside Mumbai and Pune. Each one is marked with a confidence level in the register.
- **Old counts.** Census 2011 and Economic Census 2013 are the latest public counts.
- **No MDR income.** Small merchants pay zero MDR under the current rules (checked on the DFS FAQ, Sep 2026), so the model earns from rental, app and loan referrals only.

## Data and licences

- PhonePe Pulse: [CDLA-Permissive-2.0](https://github.com/PhonePe/pulse/blob/main/LICENSE)
- District boundaries: geoBoundaries IND ADM2, ODbL 1.0
- Census 2011 figures via Wikipedia district pages (text CC BY-SA 4.0), saved with revision IDs
- MoSPI Sixth Economic Census, DFS and PIB documents (public government publications)

The company, its prices and its costs are made up for this case study. Nothing here is advice to or from PhonePe or any real company.
