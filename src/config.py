"""Settings that a person might want to change. Change them here, then run `make all`.

CANDIDATES: the cities we compare. Each city is mapped to one or more Pulse districts.
To add or drop a city, edit this dict only. Everything else reruns from it.

ops_ease is a JUDGEMENT score from 1 (hard) to 5 (easy) for a small team based in Mumbai.
It is not data. The reasons are written next to each score so anyone can disagree with them.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
EXTERNAL = ROOT / "data" / "external"

LATEST = "2026Q3"            # last quarter in the Pulse release we cloned
HOLDOUT_QUARTERS = 4         # forecast backtest: hold out the last 4 quarters
FORECAST_START = "2021Q1"    # first quarter used to fit the forecast (after the 2018 to 2020 take-off)

# Where the startup already runs. Excluded from the candidate list, kept as a benchmark.
HOME = {
    "Mumbai": {"state": "maharashtra", "districts": ["mumbai", "mumbai suburban"], "population_2011": 3_145_966 + 9_332_481},
    "Pune": {"state": "maharashtra", "districts": ["pune"], "population_2011": 9_426_959},
}

# population_2011: Census 2011 district totals, as listed on Wikipedia's "List of districts in India"
# (revision 1388070484, CC BY-SA 4.0). Checked row by row against the raw page text.
# urban_pop_2011: the urban part of those districts, from each district's Wikipedia article
# (Census 2011 figures; raw page text saved in data/external/wikipedia/). Used for market sizing,
# because a kirana soundbox is sold in towns, not villages.
CANDIDATES = {
    "Bengaluru": {"state": "karnataka", "districts": ["bengaluru urban"], "population_2011": 9_588_910,
                  "urban_pop_2011": round(9_588_910 * 0.9094), "urban_source": "90.94% urban (Bengaluru Urban district article)",
                  "ops_ease": 3, "ops_note": "Big hiring pool, but high salaries and rents, and Kannada for field sales"},
    "Hyderabad": {"state": "telangana", "districts": ["hyderabad", "medchal malkajgiri", "rangareddy"],
                  "population_2011": 3_943_323 + 2_542_203 + 2_551_731,
                  "urban_pop_2011": 3_943_323 + 2_230_245 + 1_420_152, "urban_source": "Hyderabad 100%; Medchal-Malkajgiri 2,230,245 and Ranga Reddy 1,420,152 urban (district articles)",
                  "ops_ease": 3, "ops_note": "Hindi and Urdu widely spoken; city spreads over 3 districts, so field routes are long"},
    "Chennai": {"state": "tamil-nadu", "districts": ["chennai"], "population_2011": 7_139_882,
                "urban_pop_2011": 7_139_882, "urban_source": "ASSUMPTION: 100% urban; the article gives no figure",
                  "ops_ease": 2, "ops_note": "Tamil needed for field sales; no team member speaks it today"},
    "Ahmedabad": {"state": "gujarat", "districts": ["ahmedabad"], "population_2011": 7_208_200,
                  "urban_pop_2011": round(7_208_200 * 0.8556), "urban_source": "85.56% urban (Ahmedabad district article)",
                  "ops_ease": 4, "ops_note": "Close to Mumbai (train or 1 hour flight), Gujarati and Hindi, many Mumbai traders have links"},
    "Surat": {"state": "gujarat", "districts": ["surat"], "population_2011": 6_081_322,
              "urban_pop_2011": round(6_081_322 * 0.7974), "urban_source": "79.74% urban (Surat district article)",
                  "ops_ease": 4, "ops_note": "Nearest out-of-state city (about 4 hours by train); Gujarati and Hindi"},
    "Jaipur": {"state": "rajasthan", "districts": ["jaipur"], "population_2011": 6_626_178,
               "urban_pop_2011": round(6_626_178 * 0.5240), "urban_source": "52.40% urban (Jaipur district article)",
                  "ops_ease": 3, "ops_note": "Hindi; further away, new state set-up (GST, shop licence)"},
    "Lucknow": {"state": "uttar-pradesh", "districts": ["lucknow"], "population_2011": 4_588_455,
                "urban_pop_2011": 3_038_996, "urban_source": "3,038,996 urban (Lucknow district article infobox)",
                  "ops_ease": 3, "ops_note": "Hindi; far from Mumbai, new state set-up"},
    "Indore": {"state": "madhya-pradesh", "districts": ["indore"], "population_2011": 3_272_335,
               "urban_pop_2011": round(3_272_335 * 0.7409), "urban_source": "74.09% urban (Indore district article)",
                  "ops_ease": 4, "ops_note": "Hindi, compact city, short flight; new state set-up"},
    "Nagpur": {"state": "maharashtra", "districts": ["nagpur"], "population_2011": 4_653_171,
               "urban_pop_2011": round(4_653_171 * 0.6831), "urban_source": "68.31% urban (Nagpur district article body; its infobox says 64.26%)",
                  "ops_ease": 4, "ops_note": "Same state (no new GST registration), Marathi and Hindi; needs a flight or overnight train"},
    "Nashik": {"state": "maharashtra", "districts": ["nashik"], "population_2011": 6_109_052,
               "urban_pop_2011": round(6_109_052 * 0.4253), "urban_source": "42.53% urban (Nashik district article)",
                  "ops_ease": 5, "ops_note": "Same state, about 4 hours by road from Mumbai, Marathi and Hindi"},
}

# Scorecard weights (must add up to 1). Change them here or on the City_Scorecard sheet in Excel.
WEIGHTS = {"size": 0.30, "growth": 0.25, "engagement": 0.15, "ops_ease": 0.15, "competition": 0.15}

N_PICKS = 3
