# Deck outline: UPI city expansion

Six slides for a 10-minute talk to the founders, plus one appendix slide. Speaker notes are below each title
and are also in the .pptx notes. Built by scripts/build_deck.py from data/processed/, so the numbers match the model.

## 1. The answer

**Title:** Open Surat, then Ahmedabad and Hyderabad, with Surat as a 90-day test first

**Speaker notes:** The recommendation is Surat, Ahmedabad and Hyderabad, opened one after another rather than all at once. These are the three highest-scoring cities among the ten candidates whose P&L covers a city team within 24 months. Nashik scored third but its market is too small to pay for a city team, so Ahmedabad takes its place. The honest catch is the unit economics: LTV/CAC is 1.51x in the Base case, so the cash put in (₹3.3 crore at peak if all three run) does not come back inside two years. That is why Surat goes first as a 90-day test with clear kill criteria.

## 2. The markets

**Title:** PhonePe payments keep growing in every candidate city, fastest in Surat, Lucknow and Nashik

**Speaker notes:** All ten candidate cities are still growing 16 to 29 percent a year on PhonePe, so there is no shrinking market here. Surat, Lucknow, Nashik and Ahmedabad grow fastest. The big southern metros, Bengaluru and Chennai, are slower. Payments to merchants are now 64% of PhonePe transactions, up from 40% in 2019, which is the market a soundbox serves. One caution: Pulse is PhonePe only, so levels mix real activity with PhonePe's share in each state; growth rates are the fairer comparison. On pricing rules: from 15 October 2026 UPI payments above ₹2,000 to larger merchants carry 0.4% MDR, but small merchants under ₹1 lakh a month stay at zero, which covers most kiranas.

## 3. How we chose

**Title:** We scored 10 cities on 5 pillars, then kept only those whose P&L can pay for a city team

**Speaker notes:** Each city gets a score from 0 to 100 on five pillars, scaled against the other nine, and the weights are on the chart. Size uses Census urban population and PhonePe merchant counts together, because PhonePe transactions alone mostly show where PhonePe is strong, not where the market is big. Competition is the number of PhonePe merchants per 1,000 people: more means more shops already have a QR and probably a soundbox. Ease of operations is my judgement and is written down with reasons. Then a second test: the city's 24-month P&L must cover a city team. Nashik scores third but fails this, so Ahmedabad comes in. The picks hold up when the weights change: with the same P&L test, Hyderabad is in the top three under all six weight sets I tried, and Surat and Ahmedabad under five of six.

## 4. The money

**Title:** Each shop pays back in 20 months; each city covers its running costs by month 7

**Speaker notes:** Per shop: about ₹125 a month of revenue, mostly the ₹99 rental, and ₹95 left after SIM, cloud and support. Signing a shop costs ₹1,501. Allowing for churn, it takes about 20 months to earn that back, and LTV/CAC is 1.51x. At city level, a city covers its monthly running costs by month 6 or 7, but the launch cost, devices and sales spend are not earned back inside 24 months. In the Bull case, with higher price, lower churn and more app take-up, Surat and Ahmedabad are back in cash by month 24 and Hyderabad is close. So the plan is a bet on improving the unit economics, and Surat is where we test that bet cheaply.

## 5. Risks and kill criteria

**Title:** Price and churn decide whether this works; in the Bear case no city covers its costs, so we stop

**Speaker notes:** The tornado shows which inputs matter most. Price is the biggest lever: ₹79 instead of ₹99 drops LTV/CAC to about 1.2x, ₹119 lifts it to about 1.8x. Churn and app take-up come next. If every input goes the wrong way at once, the Bear case, LTV/CAC falls below 0.5x and no city covers its costs. Important: the Bear case does not change which cities rank highest, because the ranking comes from market data. It changes whether we should expand at all. So these four kill criteria are checked in Surat before any money goes into the next city.

## 6. Next 90 days

**Title:** The next 90 days: launch Surat, test price, and decide on Ahmedabad by day 90

**Speaker notes:** The first 90 days are about learning cheaply. We open Surat only, and we split it into two price groups so we learn whether ₹119 loses many sign-ups compared with ₹99, since price is the biggest lever. A weekly cohort report tracks churn, app take-up and sales cost per shop. At day 90 we check the four kill criteria. If Surat passes, Ahmedabad opens in month 4 using the same Gujarat set-up, and Hyderabad in month 7. The ask today is approval for Surat only, with peak cash of about ₹87 lakh.

## Appendix

**Title:** Appendix: key assumptions, data limits and the forecast check

**Speaker notes:** Backup slide for questions. The table lists the assumptions that move the answer most, with Base, Bull and Bear values and how confident I am. The right side lists the main limits of the data. PhonePe share of UPI is roughly 45 to 47 percent by volume in 2026 according to NPCI-based news reports, so Pulse is a large sample but one app.
