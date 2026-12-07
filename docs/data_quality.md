# Data quality notes

This page covers what I checked in the data, what I found, and how each finding affects the answer. All the checks are rerun by `make tables` and `make site`, which write `data/processed/check_totals.csv`, `quality_flags.csv` and `district_geo_match.csv`.

## 1. What the Pulse data actually contains

I opened the cloned repo before writing any parser, because the folder layout has changed since older blog posts and Kaggle notebooks were written. The layout at commit `1239e9f` (data up to 2026 Q3):

| Folder | What it holds | Used for |
|---|---|---|
| `data/map/transaction/hover/country/india/state/<state>/<year>/<q>.json` | Transaction count and amount (₹) for each district | `district_quarter_txn.csv` |
| `data/map/user/hover/.../state/<state>/<year>/<q>.json` | Registered users per district, life to date | `district_quarter_users.csv` |
| `data/map/merchant/hover/.../state/<state>/<year>/<q>.json` | Registered merchants per district, life to date | `district_quarter_users.csv` |
| `data/map/transaction/hover/country/india/<year>/<q>.json` | Count and amount per state | checking the district sums |
| `data/aggregated/transaction/country/india/state/<state>/<year>/<q>.json` | Count per state and payment type (P2P, Retail, Utility) | `state_quarter_txn_by_type.csv` |

**Not in this release:** app opens, phone brands, and amounts by payment type. So the brief's "app opens per user" metric cannot be built. I used transactions per registered user per quarter as the engagement measure instead.

**Pulse calls merchant payments "Retail".** In this repo "Retail" and "merchant payments" mean the same thing.

## 2. Output tables

| File | Rows | Grain |
|---|---|---|
| `district_quarter_txn.csv` | 27,405 | state x district x quarter, 2018 Q1 to 2026 Q3 (35 quarters) |
| `district_quarter_users.csv` | 27,411 | state x district x quarter, registered users and merchants |
| `state_quarter_txn_by_type.csv` | 3,779 | state x quarter x payment type |

The number of districts goes from 777 in 2018 Q1 to 786 in 2026 Q3 as states split districts.

## 3. Do the totals add up?

For every state and quarter I compared the sum of its districts with Pulse's own state total, and the sum of payment types with the same total.

| Check | Largest gap across all state-quarters |
|---|---|
| District transaction counts vs state count | 0.000000% |
| Payment-type counts vs state count | 0.000000% |
| District amounts vs state amount | 0.00000000002% (floating point rounding) |

So no district or quarter was lost or double counted in parsing.

## 4. Things that look odd (103 flags)

`quality_flags.csv` lists every case found by four simple rules:

| Rule | Cases | What it usually means |
|---|---|---|
| Transactions doubled or halved in one quarter | 50 | Mostly 2019 Q1 (fast early growth) and 2020 Q2 (the first COVID lockdown). Real events, not errors. |
| Registered merchants fell more than 10% in a quarter | 31 | A life-to-date count should never fall. Some line up with district splits; the rest look like clean-ups on PhonePe's side. Not explained in the Pulse docs. |
| Registered users fell more than 10% in a quarter | 10 | Mostly Delhi and Andhra Pradesh in 2026 Q3, when new districts were carved out. |
| District not present in every quarter | 11 | New districts (for example Polavaram and Markapuram in Andhra Pradesh, three new Delhi districts in 2026 Q3) |
| Registered merchants missing | 1 rule, 1,885 district-quarters | Merchant counts start in 2022 Q4. Earlier quarters are blank. |

**Effect on the candidate cities.** Only these flags touch a candidate or home district:

- Hyderabad, Medchal Malkajgiri, Rangareddy, Bengaluru Urban and Jaipur doubled in 2019 Q1, and Hyderabad, Pune and Chennai halved in 2020 Q2 (lockdown). Both are outside every window used in the scorecard (last four quarters, the four before that, and the same four quarters three years ago).
- Lucknow's registered merchants fell from 357,255 to 320,646 in 2023 Q1. The latest count is used, so the dip does not affect the score.
- None of the 2026 Q3 district splits are in a candidate city.

## 5. District names: Pulse vs the map vs the city list

Three name lists have to line up: Pulse district names, the geoBoundaries map (2021 boundaries), and the district lists in `src/config.py`.

**Pulse.** Names end in " district" in raw form ("nicobar district"). `clean_district()` drops the suffix and lowercases. The raw name is kept in `district_raw` so the change can be checked.

**Map matching** (`src/geo_match.py`). Each map shape is matched to a Pulse district in the same state, in this order:

| Step | Shapes matched | Example |
|---|---|---|
| Exact name after cleaning | 612 | Surat = surat |
| Written alias for a renamed or respelled district | 94 | Ahmadabad = ahmedabad, Hoshangabad = narmadapuram, Baramula = baramulla |
| Close spelling (difflib ratio of 0.84 or more) | 27 | Aravali = aravalli, Hazaribagh = hazaribag, Unokoti = unakoti |
| Exact name, but in a different state on the map | 1 | Yanam (Puducherry) |
| No match | 1 | a Ladakh shape labelled "DATA NOT AVAILABLE" |

So 734 of 735 map shapes have Pulse data. Going the other way, Pulse districts with no map shape (mostly districts created after 2021) account for 5.3% of transactions in 2026 Q3. They show in grey on the map but are still counted in every table and score. The full match table, with the method for each shape, is in `data/processed/district_geo_match.csv`.

**City list.** Each candidate city is mapped to one or more Pulse districts by hand (see `docs/candidate_cities.md`). Hyderabad is the only city that needs three districts, because the city spreads over Hyderabad, Medchal Malkajgiri and Rangareddy. Mumbai is Mumbai plus Mumbai Suburban.

## 6. Bias and limits to keep in mind

1. **PhonePe only.** Pulse covers one app with about 45 to 46% of UPI volume in 2026. Its share is not the same in every state, so a city can look big partly because PhonePe is strong there. This is why the scorecard's size pillar uses Census urban population alongside the PhonePe merchant count, and why growth rates (which cancel out a steady share) get a full pillar.
2. **Life-to-date counts.** Registered users and merchants never drop off, so they overstate how many are active today. They are used for comparison between cities, not as a count of live shops.
3. **Old population figures.** Census 2011 is the latest census. City sizes are 15 years old. Fast-growing cities (Surat, Bengaluru) are probably understated more than others.
4. **Old shop counts.** The 2013 Economic Census is the latest public shop count, grown forward at an assumed rate (A21).
5. **District, not city.** Pulse is by district. Rural parts of a district are included. Using urban population for size limits this, but transaction counts still include the rural part.
6. **Merchant payments by state, not district.** The payment-type split is only at state level. The district estimate of merchant transactions assumes each district has its state's share.
