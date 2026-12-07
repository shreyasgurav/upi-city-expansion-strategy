# Data

| Folder | What | In git? |
|---|---|---|
| `raw/pulse/` | PhonePe Pulse repo, pinned commit `1239e9f` (data to 2026 Q3). Get it with `make data`. | No (about 50 MB) |
| `external/wikipedia/` | Wikipedia district pages (wikitext) for Census 2011 population, with revision IDs in the file names | Yes |
| `external/geoboundaries/` | geoBoundaries India ADM2 (districts) and ADM1 (states), simplified GeoJSON, ODbL 1.0 | Yes |
| `processed/` | Every table the analysis produces, written by the scripts in `scripts/` | Yes |

## Main processed tables

| File | Grain | Written by |
|---|---|---|
| `district_quarter_txn.csv` | state, district, quarter: transaction count and amount (₹) | `build_tables.py` |
| `district_quarter_users.csv` | state, district, quarter: registered users and merchants (life to date) | `build_tables.py` |
| `state_quarter_txn_by_type.csv` | state, quarter, payment type: transaction count | `build_tables.py` |
| `check_totals.csv` | districts and payment types vs Pulse state totals | `build_tables.py` |
| `quality_flags.csv` | 103 odd-looking rows with the rule that caught them | `build_tables.py` |
| `city_metrics.csv`, `scorecard.csv` | one row per city | `run_eda_scorecard.py` |
| `market_sizing.csv`, `unit_economics.csv`, `city_pnl_*.csv`, `tornado.csv`, `twoway_cac_churn.csv`, `decision.csv` | money side, by scenario | `run_model.py` |
| `forecast_*.csv` | backtest, holdout and next 4 quarters | `run_forecast.py` |
| `district_geo_match.csv` | each map shape, its Pulse district and how they were matched | `build_site.py` |

Amounts are in rupees. Quarters are written `2026Q3`.
