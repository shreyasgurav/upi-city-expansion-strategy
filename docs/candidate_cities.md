# Candidate cities

The company is live in Mumbai and Pune. These are the ten cities it could open next. The list lives in `src/config.py` (`CANDIDATES`). To change it, edit that dictionary and run `make all`. Every table, the Excel model, the site and the deck will update.

## Why these ten

I started from the cities a Mumbai-based field-sales team could realistically reach, then kept a mix so the scorecard has real choices to make:

- **Large metros** (Bengaluru, Hyderabad, Chennai): very large populations, but expensive to run. Bengaluru and Hyderabad are also the most crowded with PhonePe merchants.
- **Gujarat** (Ahmedabad, Surat): close to Mumbai, many Mumbai traders have links there, fast growth.
- **Large non-metro state capitals** (Jaipur, Lucknow): big populations, a new state to set up in.
- **Mid-size cities with a strong trading base** (Indore, Nagpur, Nashik): cheaper to run. Nagpur and Nashik are in Maharashtra, so no new state set-up.

Left out on purpose: Delhi NCR and Kolkata (very large, very crowded, and far from the Mumbai team; worth a separate look once the model is proven), and Thane and Navi Mumbai (these are an extension of Mumbai, not a new city).

## City to district mapping

Pulse reports by district, so each city is one or more districts.

| City | State | Pulse districts | Population 2011 | Urban population 2011 | How urban population was found |
|---|---|---|---:|---:|---|
| Bengaluru | Karnataka | bengaluru urban | 95,88,910 | 87,20,155 | 90.94% urban, Bengaluru Urban district article |
| Hyderabad | Telangana | hyderabad + medchal malkajgiri + rangareddy | 90,37,257 | 75,93,720 | Hyderabad 100% urban; Medchal-Malkajgiri 22,30,245 and Ranga Reddy 14,20,152 urban, from the district articles |
| Chennai | Tamil Nadu | chennai | 71,39,882 | 71,39,882 | Assumed 100% urban; the article gives no figure, and Chennai district is entirely city |
| Ahmedabad | Gujarat | ahmedabad | 72,08,200 | 61,67,336 | 85.56% urban, district article |
| Surat | Gujarat | surat | 60,81,322 | 48,49,246 | 79.74% urban, district article |
| Jaipur | Rajasthan | jaipur | 66,26,178 | 34,72,117 | 52.40% urban, district article |
| Lucknow | Uttar Pradesh | lucknow | 45,88,455 | 30,38,996 | Urban count in the district article infobox |
| Indore | Madhya Pradesh | indore | 32,72,335 | 24,24,473 | 74.09% urban, district article |
| Nagpur | Maharashtra | nagpur | 46,53,171 | 31,78,581 | 68.31% urban from the article body (its infobox says 64.26%; I used the body figure) |
| Nashik | Maharashtra | nashik | 61,09,052 | 25,98,180 | 42.53% urban, district article |
| *Mumbai (home)* | Maharashtra | mumbai + mumbai suburban | 1,24,78,447 | | Benchmark only |
| *Pune (home)* | Maharashtra | pune | 94,26,959 | | Benchmark only |

Population figures are Census 2011 as quoted on Wikipedia. The page text is saved in `data/external/wikipedia/` with the revision ID, so anyone can check the exact version I read.

## Ease of operations (my judgement)

This is the only score that is not from data. It is written down here so it can be argued with. 5 is easiest for a Mumbai team.

| City | Score | Reason |
|---|---:|---|
| Nashik | 5 | Same state, about 4 hours by road from Mumbai, Marathi and Hindi |
| Ahmedabad | 4 | Close to Mumbai (train or a 1 hour flight), Gujarati and Hindi, many Mumbai traders have links |
| Surat | 4 | Nearest out-of-state city (about 4 hours by train), Gujarati and Hindi |
| Nagpur | 4 | Same state (no new GST registration), Marathi and Hindi, but needs a flight or overnight train |
| Indore | 4 | Hindi, compact city, short flight; new state set-up |
| Bengaluru | 3 | Big hiring pool, but high salaries and rents, and Kannada for field sales |
| Hyderabad | 3 | Hindi and Urdu widely spoken; the city spreads over 3 districts, so field routes are long |
| Jaipur | 3 | Hindi; further away, new state set-up (GST, shop licence) |
| Lucknow | 3 | Hindi; far from Mumbai, new state set-up |
| Chennai | 2 | Tamil needed for field sales; no team member speaks it today |

The scorecard was also run with this pillar set to zero weight. The top three then become Hyderabad, Surat and Bengaluru, so the judgement call matters for the third pick but not the first two. See `docs/methodology.md`.
