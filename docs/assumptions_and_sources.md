# Assumptions and sources register

Every number the model uses is listed here with where it came from.

- **FACT**: read from a published source. The link is given.
- **DERIVED**: worked out from facts. The working is shown.
- **ASSUMPTION**: my own estimate. The confidence column says how sure I am. Change it in `src/assumptions.py` (or in the blue cells of the Excel `Assumptions` sheet) and rerun.

Date checked is the day I last opened the source. Base values are shown; Bull and Bear values are in the second table.

## Facts

| ID | Item | Value | Type | Source | Date checked | Confidence |
|---|---|---|---|---|---|---|
| F01 | PhonePe Pulse transaction, user and merchant counts by district and quarter | 2018 Q1 to 2026 Q3 | FACT | [PhonePe Pulse repo](https://github.com/PhonePe/pulse), commit `1239e9f` (30 Nov 2026). Licence: [CDLA-Permissive-2.0](https://github.com/PhonePe/pulse/blob/main/LICENSE) | 2026-12-07 | High for PhonePe, see F04 |
| F02 | MDR on UPI payments to merchants (P2M) | 0.4% on payments above ₹2,000, capped at ₹300 (reached at ₹75,000), from 15 Oct 2026 | FACT | [Department of Financial Services FAQ on MDR for select UPI P2M transactions](https://financialservices.gov.in/sites/default/files/2026-09/FAQs---Merchant-Discount-Rate--MDR--on-Select-UPI--P2M--Transactions_0.pdf) (Sep 2026) | 2026-12-07 | High |
| F03 | MDR for small merchants (P2PM, up to ₹1 lakh a month) | Zero | FACT | Same DFS FAQ as F02 | 2026-12-07 | High |
| F04 | Incentive for low-value BHIM-UPI P2M payments | Zero MDR plus 0.15% incentive to banks on P2M payments up to ₹2,000 for small merchants; outlay ₹1,500 crore for FY 2024-25 | FACT | [PIB release on the Cabinet decision, Mar 2025](https://pib.gov.in/PressReleasePage.aspx?PRID=2112874) | 2026-12-07 | High |
| F05 | Budget for the UPI and RuPay incentive in FY 2026-27 | ₹2,000 crore | FACT | [Business Standard, 1 Feb 2026](https://www.business-standard.com/budget/news/upi-rupay-subsidy-fy27-rs-2000-crore-mdr-126020100741_1.html) | 2026-12-07 | Medium (news report of the budget) |
| F06 | PhonePe share of UPI transaction volume | 45.3% (Oct 2026); 46.2% (May 2026) | FACT | NPCI app-wise UPI statistics ([NPCI](https://www.npci.org.in/what-we-do/upi/upi-ecosystem-statistics)) as reported in the press, for example [Angel One on April 2026 data](https://www.angelone.in/news/unlisted-companies/phonepe-maintains-upi-lead-with-over-10-billion-transactions-in-april-2026) | 2026-12-07 | Medium (monthly figures move by about a point) |
| F07 | PhonePe SmartSpeaker pricing | Monthly plan: ₹318 setup plus ₹125 a month. Zero-rental plan: ₹999 setup plus ₹25 a month | FACT | [PhonePe merchant help: SmartSpeaker charges](https://cms.phonepe.com/en/mx/merchant-help/phonepe-smartspeaker/about-phonepe-smartspeaker/what-are-charges-applicable-phonepe-smartspeaker) | 2026-12-07 | Medium (help page, may change without notice) |
| F08 | Paytm Soundbox average rental | About ₹125 a month | FACT | TechCrunch report from 2023 to 2024 coverage (a reported average; varies by merchant and offer) | 2026-12-07 | Low (old and an average) |
| F09 | India population, Census 2011 | 1,210,854,977 | FACT | Census of India 2011, primary census abstract | 2026-12-07 | High |
| F10 | City population and urban population, Census 2011 | See `docs/candidate_cities.md` | FACT | Census 2011 figures as quoted on the Wikipedia district pages, saved in `data/external/wikipedia/` with revision IDs. Text licence CC BY-SA 4.0 | 2026-12-07 | High (checked line by line against the saved page text) |
| F11 | Non-farm establishments in India, Sixth Economic Census (2013) | 58.5 million | FACT | [MoSPI, 6th Economic Census, highlights](https://www.mospi.gov.in/sites/default/files/economic-census/sixth_economic_census/all_india/5_Highlights_6ecRep.pdf) | 2026-12-07 | High |
| F12 | Share of those establishments in retail trade | 35.41% | FACT | Same MoSPI report as F11 | 2026-12-07 | High |
| F13 | Growth in establishments from the 5th (2005) to the 6th (2013) Economic Census | 41.79% | FACT | Same MoSPI report as F11 | 2026-12-07 | High |
| F14 | District boundaries | geoBoundaries India ADM2 and ADM1, simplified | FACT | [geoBoundaries gbOpen IND](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/). Licence: ODbL 1.0 | 2026-12-07 | Medium (2021 boundaries; newer districts missing, see `docs/data_quality.md`) |

The 7th Economic Census results were not public on the date checked, so the 2013 census is the latest shop count available.

## Derived values

| ID | Item | Value | Type | Working | Date checked | Confidence |
|---|---|---|---|---|---|---|
| D01 | Establishments per 1,000 people (2013) | 48.3 | DERIVED | F11 / F09 x 1,000 | 2026-12-07 | Medium (uses 2011 population for a 2013 count) |
| D02 | Yearly growth in establishments, 2005 to 2013 | 4.46% | DERIVED | (1 + F13) ^ (1/8) - 1 | 2026-12-07 | High |
| D03 | Retail shops in a city today (TAM) | Urban pop x 48.3 / 1,000 x 35.41% x (1 + A21) ^ 13 | DERIVED | D01, F12, A21; 13 years from 2013 to 2026 | 2026-12-07 | Low to medium |
| D04 | Revenue per shop per month (ARPU), Base | ₹124.68 | DERIVED | A01 + A04 x A03 + A05 x A06 x A07 / 12 | 2026-12-07 | Follows the inputs |
| D05 | Contribution per shop per month, Base | ₹94.68 (gross margin 75.9%) | DERIVED | D04 - A10 - A11 | 2026-12-07 | Follows the inputs |
| D06 | Up-front cost per shop (the "CAC" in LTV/CAC), Base | ₹1,501 outside metros, ₹1,641 in metros | DERIVED | A08 + A09 x cost index - A02 | 2026-12-07 | Follows the inputs |
| D07 | Payback per shop, allowing for churn, Base | 19.9 months (22.4 in metros) | DERIVED | ln(1 - D06 x A12 / D05) / ln(1 - A12) | 2026-12-07 | Follows the inputs |
| D08 | LTV over 36 months, Base | ₹2,265; LTV/CAC 1.51x (1.38x in metros) | DERIVED | D05 x (1 - (1 - A12) ^ 36) / A12 | 2026-12-07 | Follows the inputs |
| D09 | Active shops a city needs to cover its fixed cost, Base | 2,640 (3,168 in metros) | DERIVED | A14 x cost index / D05 | 2026-12-07 | Follows the inputs |
| D10 | Merchant payments as a share of PhonePe transactions | 64.2% in 2026 Q3, up from 40.3% in 2019 Q1 | DERIVED | Pulse "Merchant payments" / all types, India | 2026-12-07 | High for PhonePe |

## Assumptions (Base, Bull, Bear)

All are my own estimates for a seed-stage company with no data of its own outside Mumbai and Pune. The first thing to do after launch is replace the Low confidence ones with real numbers.

| ID | Item | Base | Bull | Bear | Type | Basis | Date checked | Confidence |
|---|---|---|---|---|---|---|---|---|
| A01 | Soundbox rental per month | ₹99 | ₹119 | ₹79 | ASSUMPTION | Priced under PhonePe's ₹125 plan (F07) and Paytm's reported ₹125 (F08) | 2026-12-07 | Medium |
| A02 | One-time setup fee | ₹199 | ₹249 | ₹0 | ASSUMPTION | PhonePe charges ₹318 (F07); Bear waives it to win shops | 2026-12-07 | Medium |
| A03 | App subscription per month | ₹149 | ₹149 | ₹149 | ASSUMPTION | Stock, credit (udhaar) book and GST bills. No public benchmark found | 2026-12-07 | Low |
| A04 | Share of shops that also pay for the app | 15% | 25% | 8% | ASSUMPTION | Untested; biggest unknown on the revenue side | 2026-12-07 | Low |
| A05 | Share of active shops that take a loan in a year | 4% | 6% | 2% | ASSUMPTION | Loans come from an NBFC partner; we earn only a referral fee | 2026-12-07 | Low |
| A06 | Average loan size | ₹50,000 | ₹60,000 | ₹40,000 | ASSUMPTION | Small working-capital loan for a kirana | 2026-12-07 | Low |
| A07 | Referral fee paid by the lender | 2.0% | 2.5% | 1.5% | ASSUMPTION | Share of the loan amount | 2026-12-07 | Low |
| A08 | Soundbox hardware cost (4G, landed) | ₹1,000 | ₹900 | ₹1,200 | ASSUMPTION | No public bill of materials. Get two quotes before launch | 2026-12-07 | Low |
| A09 | Field sales cost per shop signed | ₹700 | ₹550 | ₹950 | ASSUMPTION | Rep salary and incentive / shops signed. Check against Mumbai and Pune | 2026-12-07 | Medium |
| A10 | SIM, data and cloud per shop per month | ₹20 | ₹18 | ₹25 | ASSUMPTION | | 2026-12-07 | Medium |
| A11 | Support and repairs per shop per month | ₹10 | ₹8 | ₹15 | ASSUMPTION | | 2026-12-07 | Medium |
| A12 | Monthly churn (shops that return the device) | 2.5% | 1.75% | 4.0% | ASSUMPTION | 2.5% a month is about 26% a year | 2026-12-07 | Medium |
| A13 | LTV cap | 36 months | 36 | 36 | ASSUMPTION | No value counted beyond 3 years | 2026-12-07 | High |
| A14 | City fixed cost per month (manager, ops, office, local marketing) | ₹2.5 lakh | ₹2.25 lakh | ₹3 lakh | ASSUMPTION | Before the metro cost index | 2026-12-07 | Medium |
| A15 | One-time launch cost per city | ₹5 lakh | ₹4 lakh | ₹7 lakh | ASSUMPTION | Hiring, set-up, first marketing | 2026-12-07 | Medium |
| A16 | Sales reps in month 1 | 4 | 4 | 4 | ASSUMPTION | A plan, not an estimate | 2026-12-07 | High |
| A17 | Reps added per month | 2 | 2 | 2 | ASSUMPTION | A plan | 2026-12-07 | High |
| A18 | Most reps per city | 15 | 15 | 15 | ASSUMPTION | A plan | 2026-12-07 | High |
| A19 | Shops signed per rep per month | 60 | 70 | 45 | ASSUMPTION | About 2 to 3 a working day | 2026-12-07 | Medium |
| A20 | Cost index for Bengaluru, Hyderabad, Chennai | 1.2x | 1.15x | 1.3x | ASSUMPTION | Higher salaries and rent; applied to fixed cost and sales cost | 2026-12-07 | Low |
| A21 | Yearly growth in establishments since 2013 | 3.0% | 4.46% | 1.5% | ASSUMPTION | Bull uses the 2005 to 2013 pace (D02) | 2026-12-07 | Low |
| A22 | Share of retail shops that fit a soundbox | 80% | 85% | 70% | ASSUMPTION | Leaves out big stores and shops with no fixed counter | 2026-12-07 | Medium |
| A23 | Share of serviceable shops we sign within 24 months (SOM) | 5% | 8% | 3% | ASSUMPTION | Paytm and PhonePe already serve many shops | 2026-12-07 | Low |
| A24 | Ease of operations score per city (1 to 5) | See `docs/candidate_cities.md` | | | ASSUMPTION | My judgement on language, distance, state set-up and hiring, written down per city | 2026-12-07 | Low |
| A25 | Scorecard weights | Size 30%, growth 25%, engagement 15%, ease of operations 15%, competition 15% | | | ASSUMPTION | Six other weight sets tested, see `docs/methodology.md` | 2026-12-07 | Medium |

## What the MDR and incentive rules mean for this business

- Most kiranas take well under ₹1 lakh a month on UPI, so they stay at zero MDR (F03). A soundbox company cannot earn a cut of the payment from them. Revenue has to come from the device rental, the app and lending referrals, which is how the model is built.
- The 0.4% MDR (F02) applies only to bigger merchants and only to payments above ₹2,000. It does not change the model, because the target shops are small.
- The incentive (F04, F05) is paid to banks and app providers, not to soundbox companies, so it is not counted as revenue. It does keep zero MDR in place for small merchants, which is why the rental model is the realistic one.
