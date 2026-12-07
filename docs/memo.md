# Memo: which three cities to open next

**To:** Founders
**From:** Strategy and analytics
**Date:** 7 December 2026
**Decision needed:** Approve the Surat launch now (peak cash about ₹87 lakh). Ahmedabad and Hyderabad follow only if Surat passes four checks at day 90.

## The answer

Open **Surat, Ahmedabad and Hyderabad**, one after another: Surat in month 1, Ahmedabad in month 4, Hyderabad in month 7. Only Surat is approved today.

These are the three highest-scoring cities, out of ten, whose 24-month P&L can pay for a city team. Nashik scored third but is too small: even at full reach it would have about 2,611 active shops, and a city team needs about 2,640 to cover its monthly cost. So Ahmedabad takes its place.

## Why these three

| | Surat | Ahmedabad | Hyderabad |
|---|---|---|---|
| Score (0 to 100) and rank | 57.4, 2nd | 53.1, 4th | 58.9, 1st |
| PhonePe transaction growth, last 4 quarters vs the 4 before | 29% | 24% | 21% |
| Urban population (Census 2011) | 48 lakh | 62 lakh | 76 lakh |
| PhonePe merchants per 1,000 people | 66 | 72 | 151 |
| Ease of operations (1 to 5) | 4 | 4 | 3 |
| Covers monthly running cost from (Base) | month 6 | month 6 | month 7 |
| Peak cash needed (Base) | ₹87 lakh | ₹1.04 crore | ₹1.40 crore |

- **Surat** has the fastest growth of all ten cities and few PhonePe merchants per person, so there is room for a new soundbox. It is four hours from Mumbai.
- **Ahmedabad** has the same strengths at a larger size and shares a state set-up with Surat (one GST registration, one language).
- **Hyderabad** is the largest market on the list after Bengaluru, with the highest transactions per user. It is also the most crowded of the three picks, so it goes last, once the playbook is proven.

The choice holds when the weights change. With the same P&L test, Hyderabad is in the top three under all six weight sets I tried, and Surat and Ahmedabad under five of six. Bengaluru replaces one of them only if size is weighted heavily or the ease of operations score is dropped.

## The honest catch: the unit economics are thin

| Per shop, Base case | Value |
|---|---|
| Revenue per month | ₹125 (₹99 rental, the rest app and loan referrals) |
| Left after SIM, cloud and support | ₹95 (76% gross margin) |
| Up-front cost (device, sales, minus setup fee) | ₹1,501 outside metros, ₹1,641 in metros |
| Months to earn it back, allowing for churn | 20 (22 in metros) |
| LTV over 36 months / up-front cost | 1.51x (1.38x in metros) |

LTV/CAC of 1.5x is below the 3x that investors usually look for. At city level, each city covers its monthly running costs by month 6 or 7. But the launch cost, the devices and the sales spend are not earned back within 24 months. If all three cities run on the Base plan, peak cash need is about ₹3.3 crore and it is not returned inside two years.

One more thing the model shows: with a 5% share target, a city signs all the shops it expects to win by about month 9. After that, sales spend goes only on replacing shops that leave. So a bigger city team does not help. Lower churn and higher revenue per shop do.

## Scenarios: what changes and what does not

| | Bull | Base | Bear |
|---|---|---|---|
| LTV / up-front cost | 3.08x | 1.51x | 0.46x |
| Payback per shop | 9 months | 20 months | never |
| Surat cash at month 24 | +₹21 lakh | -₹83 lakh | -₹1.37 crore |
| Cities that can pay for a team | all 10 | 8 of 10 | none |
| Top three to open | Hyderabad, Surat, Nashik | Hyderabad, Surat, Ahmedabad | do not expand |

**Does the Bear case change the city choice?** Not the ranking. The scores come from market data, which does not change between scenarios. But in the Bear case no city covers its running costs, so the decision changes from "which cities" to "do not expand yet". In the Bull case Nashik becomes big enough to pay for a team and would take Ahmedabad's place.

## What matters most

Moving one input at a time from its Bear to its Bull value, the inputs that move LTV/CAC the most are:

1. **Rental price**: ₹79 gives 1.19x, ₹119 gives 1.83x.
2. **Churn**: 4% a month gives 1.21x, 1.75% gives 1.70x.
3. **App take-up**: 8% gives 1.34x, 25% gives 1.75x.
4. **Sales cost per shop**: ₹950 gives 1.29x, ₹550 gives 1.68x.
5. **Device cost**: ₹1,200 gives 1.33x, ₹900 gives 1.62x.

Price is the biggest lever, so the Surat launch tests it directly.

## Kill criteria, checked in Surat at day 90

Stop before opening the next city if any of these is true:

| Check | Stop if | Why this level |
|---|---|---|
| Churn | Above 3.5% a month for 2 months in a row | At 4%, a shop takes 25 months to pay back |
| Sales cost | Above ₹950 per shop signed | The Bear value; LTV/CAC falls to 1.29x |
| Shops | Under 600 active in Surat by day 90 | The plan is about 790 |
| App take-up | Under 10% of shops paying for the app | Bear is 8%; the app is the second revenue line |

## The next 90 days

1. **Days 1 to 30:** hire a city lead and 4 reps in Surat, order 1,500 devices and confirm the landed cost, split Surat into two price groups (₹99 and ₹119 a month).
2. **Days 31 to 60:** grow to 10 or more reps, start a weekly cohort report (churn, app take-up, sales cost per shop), sign an NBFC partner for loan referrals.
3. **Days 61 to 90:** read the price test and pick one price, check the four kill criteria, decide on Ahmedabad.

## What could make this wrong

- **Pulse is PhonePe only** (about 45% of UPI volume). A city can look strong partly because PhonePe is strong there. Growth rates are less affected than levels, which is why growth has its own pillar.
- **Most cost and revenue inputs are my estimates**, and several are Low confidence (app take-up, device cost, loan referrals). The Surat launch exists to replace them with real numbers.
- **Population and shop counts are old** (2011 and 2013). Shop counts are grown forward at an assumed rate.
- **Small merchants pay no MDR** under current rules, so there is no payment-fee income. If that rule changed, the economics would improve, but the plan does not count on it.

Full working: `model/UPI_City_Expansion_Model.xlsx`, `docs/methodology.md`, `docs/assumptions_and_sources.md`.
