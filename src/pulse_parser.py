"""Read the PhonePe Pulse JSON files into flat tables.

Pulse folder layout (checked against the repo cloned in data/raw/pulse, data up to Q3 2026):

    data/map/transaction/hover/country/india/state/<state>/<year>/<q>.json
        -> one row per district: transaction count and amount (rupees)
    data/map/user/hover/country/india/state/<state>/<year>/<q>.json
        -> one row per district: registered users (life to date)
    data/map/merchant/hover/country/india/state/<state>/<year>/<q>.json
        -> one row per district: registered merchants (life to date)
    data/map/transaction/hover/country/india/<year>/<q>.json
        -> one row per state: count and amount (used to check the district sums)
    data/aggregated/transaction/country/india/state/<state>/<year>/<q>.json
        -> one row per state and payment type: count only (P2P, Retail, Utility)

What is NOT in this release, although older blog posts mention it: app opens, device brands,
and amounts by payment type. So "app opens per user" cannot be worked out from this data.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

PULSE = Path(__file__).resolve().parents[1] / "data" / "raw" / "pulse" / "data"


def _quarter_files(folder: Path):
    """Yield (year, quarter, path) for every <year>/<q>.json under a folder."""
    if not folder.exists():
        return
    for year_dir in sorted(p for p in folder.iterdir() if p.is_dir() and p.name.isdigit()):
        for f in sorted(year_dir.glob("*.json")):
            yield int(year_dir.name), int(f.stem), f


def _states(kind: str, section: str = "map") -> list[Path]:
    middle = [kind, "hover"] if section == "map" else [kind]
    base = PULSE.joinpath(section, *middle, "country", "india", "state")
    return sorted(p for p in base.iterdir() if p.is_dir())


def clean_district(name: str) -> str:
    """'chhatrapati sambhaji nagar district' -> 'chhatrapati sambhaji nagar'."""
    n = name.strip().lower()
    return n[: -len(" district")] if n.endswith(" district") else n


def parse_district_txn(root: Path | None = None) -> pd.DataFrame:
    rows = []
    for state_dir in _states("transaction"):
        for year, q, f in _quarter_files(state_dir):
            for item in json.loads(f.read_text())["data"]["hoverDataList"] or []:
                m = item["metric"][0]
                rows.append({"state": state_dir.name, "district_raw": item["name"], "year": year, "quarter": q,
                             "txn_count": int(m["count"]), "txn_amount_inr": float(m["amount"])})
    return _finish(pd.DataFrame(rows))


def parse_district_registered(kind: str) -> pd.DataFrame:
    """kind = 'user' or 'merchant'. Both are life-to-date registered counts."""
    col = f"registered_{kind}s"
    rows = []
    for state_dir in _states(kind):
        for year, q, f in _quarter_files(state_dir):
            hover = json.loads(f.read_text())["data"]["hoverData"] or {}
            for name, v in hover.items():
                rows.append({"state": state_dir.name, "district_raw": name, "year": year, "quarter": q,
                             col: int(v["registeredCount"])})
    return _finish(pd.DataFrame(rows))


def parse_state_txn_by_type() -> pd.DataFrame:
    rows = []
    for state_dir in _states("transaction", section="aggregated"):
        for year, q, f in _quarter_files(state_dir):
            for item in json.loads(f.read_text())["data"]["transactionData"] or []:
                rows.append({"state": state_dir.name, "year": year, "quarter": q, "txn_type": item["name"],
                             "txn_count": int(item["paymentInstruments"][0]["count"])})
    d = pd.DataFrame(rows)
    d["period"] = pd.PeriodIndex.from_fields(year=d.year, quarter=d.quarter, freq="Q").astype(str)
    return d.sort_values(["state", "year", "quarter", "txn_type"]).reset_index(drop=True)


def parse_state_txn_totals() -> pd.DataFrame:
    """State totals as Pulse publishes them, to check that district rows add up."""
    rows = []
    for year, q, f in _quarter_files(PULSE / "map" / "transaction" / "hover" / "country" / "india"):
        for item in json.loads(f.read_text())["data"]["hoverDataList"] or []:
            m = item["metric"][0]
            rows.append({"state_name": item["name"], "year": year, "quarter": q,
                         "state_txn_count": int(m["count"]), "state_txn_amount_inr": float(m["amount"])})
    return pd.DataFrame(rows)


def parse_country_txn_by_type() -> pd.DataFrame:
    rows = []
    for year, q, f in _quarter_files(PULSE / "aggregated" / "transaction" / "country" / "india"):
        for item in json.loads(f.read_text())["data"]["transactionData"] or []:
            rows.append({"year": year, "quarter": q, "txn_type": item["name"],
                         "txn_count": int(item["paymentInstruments"][0]["count"])})
    return pd.DataFrame(rows)


def _finish(d: pd.DataFrame) -> pd.DataFrame:
    d["district"] = d["district_raw"].map(clean_district)
    d["period"] = pd.PeriodIndex.from_fields(year=d.year, quarter=d.quarter, freq="Q").astype(str)
    return d.sort_values(["state", "district", "year", "quarter"]).reset_index(drop=True)
