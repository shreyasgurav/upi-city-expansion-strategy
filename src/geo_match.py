"""Match Pulse district names to the geoBoundaries district map (IND ADM2, 2021 boundaries).

The map file has no state column, so each district shape is first put in a state by checking which
state shape (IND ADM1) holds a point inside it. Then names are matched within that state:
  1. exact match after cleaning (lower case, letters only)
  2. a hand-made alias list for renamed districts (for example Allahabad -> Prayagraj)
  3. a close spelling match (difflib, cut-off 0.84)
Pulse districts created after 2021 have no shape of their own; their parent shape then shows only
the part that is left. The match rate and every unmatched name go into docs/data_quality.md.
"""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

import pandas as pd
from shapely.geometry import shape

STATE_SLUG = {"Andaman & Nicobar": "andaman-&-nicobar-islands",
              "Dadra and Nagar Haveli and Daman and Diu": "dadra-&-nagar-haveli-&-daman-&-diu",
              "Jammu & Kashmir": "jammu-&-kashmir"}

# map name (cleaned) -> Pulse name (cleaned), only where spelling or the name itself changed
ALIASES = {
    "ahmadabad": "ahmedabad", "ahmadnagar": "ahilyanagar", "allahabad": "prayagraj", "bangalore": "bengaluruurban",
    "bangalorerural": "bengalururural", "faizabad": "ayodhya", "gurgaon": "gurugram", "mewat": "nuh",
    "osmanabad": "dharashiv", "hoshangabad": "narmadapuram", "baleshwar": "balasore", "anugul": "angul",
    "jajapur": "jajpur", "nabarangapur": "nabarangpur", "sonapur": "subarnapur", "debagarh": "deogarh",
    "kheri": "lakhimpurkheri", "jyotibaphulenagar": "amroha", "kanshiramnagar": "kasganj", "santkabirnagar": "santkabirnagar",
    "mahamaya nagar": "hathras", "mahamayanagar": "hathras", "bulandshahar": "bulandshahr", "sant ravidas nagar": "bhadohi",
    "santravidasnagarbhadohi": "bhadohi", "santravidasnagar": "bhadohi", "barabanki": "barabanki",
    "rangareddy": "rangareddy", "rangareddi": "rangareddy", "medchalmalkajgiri": "medchalmalkajgiri",
    "kanpurnagar": "kanpurnagar", "gautambuddhanagar": "gautambuddhanagar", "mysore": "mysuru", "belgaum": "belagavi",
    "bellary": "ballari", "bijapur": "vijayapura", "gulbarga": "kalaburagi", "shimoga": "shivamogga", "tumkur": "tumakuru",
    "chikmagalur": "chikkamagaluru", "chamrajnagar": "chamarajanagara", "dakshinkannad": "dakshinakannada",
    "uttarkannand": "uttarakannada", "uttarkannad": "uttarakannada", "bagalkot": "bagalkote", "davanagere": "davangere",
    "ramanagara": "bengalurusouth", "aurangabad": "chhatrapatisambhajinagar", "sabarkantha": "sabarkantha",
    "panchmahals": "panchmahals", "thedangs": "dangs", "warangalu": "hanumakonda", "warangalr": "warangal", "karbianglongwest": "westkarbianglong", "dohad": "dahod", "kachchh": "kutch", "banaskantha": "banaskantha",
    "mahesana": "mehsana", "kancheepuram": "kanchipuram", "thoothukkudi": "thoothukudi", "villupuram": "viluppuram",
    "tirunelveli": "tirunelveli", "kanniyakumari": "kanyakumari", "thenilgiris": "nilgiris", "nilgiris": "nilgiris",
    "northtwentyfourparganas": "northtwentyfourparganas", "southtwentyfourparganas": "southtwentyfourparganas",
    "purbamedinipur": "purbamedinipur", "paschimmedinipur": "paschimmedinipur", "darjiling": "darjeeling",
    "haora": "howrah", "hugli": "hooghly", "koch bihar": "coochbehar", "kochbihar": "coochbehar", "maldah": "malda",
    "puruliya": "purulia", "barddhaman": "purbabardhaman", "dakshindinajpur": "dakshindinajpur",
    "kaimurbhabua": "kaimur", "purbachamparan": "eastchamparan", "pashchimchamparan": "westchamparan",
    "pashchimisinghbhum": "westsinghbhum", "purbisinghbhum": "eastsinghbhum", "saraikelakharsawan": "saraikelakharsawan",
    "kodarma": "koderma", "sahibzadaajitsinghnagar": "sasnagar", "shahidbhagatsinghnagar": "shahidbhagatsinghnagar",
    "firozpur": "ferozepur", "muktsar": "srimuktsarsahib", "tarntaran": "tarntaran", "lahulspiti": "lahaulandspiti",
    "lahulandspiti": "lahaulandspiti", "badgam": "budgam", "baramula": "baramulla", "bandipore": "bandipora",
    "shopian": "shopian", "punch": "poonch", "rajauri": "rajouri", "leh": "leh", "lehladakh": "leh",
    "hardwar": "haridwar", "garhwal": "pauri garhwal", "pauri": "paurigarhwal", "udhamsinghnagar": "udhamsinghnagar",
    "ysr": "ysrkadapa", "kadapa": "ysrkadapa", "ysrkadapa": "ysrkadapa", "spsrnellore": "spsrnellore",
    "sripottisriramulunellore": "spsrnellore", "nellore": "spsrnellore", "visakhapatanam": "visakhapatnam",
    "anantapur": "ananthapuramu", "kurnool": "kurnool", "jagitial": "jagtial", "komarambheem": "kumurambheemasifabad",
    "jayashankar": "jayashankarbhupalpally", "jangoan": "jangaon", "yadadribhuvanagiri": "yadadribhuvanagiri",
    "rajannasircilla": "rajannasircilla", "warangalrural": "warangal", "warangalurban": "hanumakonda",
    "bhadradrikothagudem": "bhadradrikothagudem", "dantewada": "dakshinbastardantewada", "kanker": "uttarbastarkanker",
    "kabirdham": "kabeerdham", "janjgirchampa": "janjgirchampa", "kawardha": "kabeerdham",
    "eastnimar": "khandwa", "westnimar": "khargone", "narsimhapur": "narsinghpur", "agar": "agarmalwa",
    "jhunjhunun": "jhunjhunu", "dhaulpur": "dholpur", "chittaurgarh": "chittorgarh", "ganganagar": "sriganganagar",
    "papumpare": "papumpare", "eastkhasihills": "eastkhasihills", "ribhoi": "ribhoi", "marigaon": "morigaon",
    "sivasagar": "sivasagar", "kamrupmetropolitan": "kamrupmetropolitan", "kamrup": "kamrup",
    "southwestgarohills": "southwestgarohills", "northgoa": "northgoa", "southgoa": "southgoa",
    "nicobars": "nicobar", "northmiddleandaman": "northandmiddleandaman", "southandaman": "southandamans",
    "dadranagarhaveli": "dadranagarhaveli", "mumbaisuburban": "mumbaisuburban", "mumbai": "mumbai",
    "gondiya": "gondia", "raigarh": "raigad", "bid": "beed", "buldana": "buldhana", "yavatmal": "yavatmal",
    "kadapaysr": "ysrkadapa", "karimganj": "sribhumi", "purnia": "purnea", "uttarbastarkanker": "northbastarkanker",
    "koriya": "korea", "balodabazar": "balodabazarbhatapara", "balrampur": "balrampurramanujganj",
    "dakshinbastardantewada": "dantewada", "batod": "botad", "shupiyan": "shopian", "khargonewestnimar": "khargone",
    "khandwaeastnimar": "khandwa", "saiha": "siaha", "baudh": "boudh", "northdistrict": "mangan",
    "southdistrict": "namchi", "westdistrict": "gyalshing", "eastdistrict": "gangtok", "bhadradri": "bhadradrikothagudem",
    "medchal": "medchalmalkajgiri", "jogulamba": "jogulambagadwal", "sipahijula": "sepahijala",
}
ALIASES = {clean_k: clean_v for clean_k, clean_v in ((re.sub(r"[^a-z]", "", k.lower()), re.sub(r"[^a-z]", "", v.lower()))
                                                    for k, v in ALIASES.items())}


def clean(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower())


def state_of_shapes(adm2: dict, adm1: dict) -> list[str]:
    states = [(STATE_SLUG.get(f["properties"]["shapeName"], f["properties"]["shapeName"].lower().replace(" ", "-")),
               shape(f["geometry"])) for f in adm1["features"]]
    out = []
    for f in adm2["features"]:
        pt = shape(f["geometry"]).representative_point()
        hit = next((s for s, g in states if g.contains(pt)), None)
        if hit is None:  # edge cases on the coast: nearest state
            hit = min(states, key=lambda sg: sg[1].distance(pt))[0]
        out.append(hit)
    return out


def match(adm2: dict, adm1: dict, pulse: pd.DataFrame) -> pd.DataFrame:
    """One row per map shape: its state, its map name, and the Pulse district it matches (or none)."""
    shape_states = state_of_shapes(adm2, adm1)
    by_state = {s: {clean(d): d for d in g.district} for s, g in pulse.groupby("state")}
    rows, used = [], set()
    for f, st in zip(adm2["features"], shape_states):
        nm = f["properties"]["shapeName"]
        c = clean(nm)
        cand = by_state.get(st, {})
        target, how = None, None
        if c in cand:
            target, how = cand[c], "exact"
        elif ALIASES.get(c, "") in cand:
            target, how = cand[ALIASES[c]], "alias"
        else:
            close = difflib.get_close_matches(c, list(cand), n=1, cutoff=0.84)
            if close:
                target, how = cand[close[0]], "close spelling"
            else:  # a shape placed in the wrong state by the point test (e.g. Yanam, which is Puducherry)
                for st2, cand2 in by_state.items():
                    if c in cand2:
                        target, how, st = cand2[c], "exact, other state", st2
                        break
        if target is not None and (st, target) in used:
            how = f"{how}, duplicate"   # two shapes for one Pulse district (e.g. old split): keep both
        if target is not None:
            used.add((st, target))
        rows.append({"shape_id": f["properties"]["shapeID"], "map_name": nm, "state": st,
                     "pulse_district": target, "method": how or "no match"})
    return pd.DataFrame(rows)


def load_geo(folder: Path):
    adm2 = json.loads((folder / "geoBoundaries-IND-ADM2_simplified.geojson").read_text())
    adm1 = json.loads((folder / "geoBoundaries-IND-ADM1_simplified.geojson").read_text())
    return adm2, adm1
