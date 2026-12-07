"""Pulse parser on tiny hand-made JSON files laid out like the real repo."""
import json

import pandas as pd
import pytest

import pulse_parser as pp


@pytest.fixture
def fake_pulse(tmp_path, monkeypatch):
    root = tmp_path / "data"
    def write(path, obj):
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj))
    for q, (a, b) in {1: (10, 5), 2: (12, 6)}.items():
        write(f"map/transaction/hover/country/india/state/goa/2026/{q}.json",
              {"data": {"hoverDataList": [{"name": "north goa district", "metric": [{"type": "TOTAL", "count": a, "amount": a * 100.0}]},
                                          {"name": "south goa district", "metric": [{"type": "TOTAL", "count": b, "amount": b * 50.0}]}]}})
        write(f"map/user/hover/country/india/state/goa/2026/{q}.json",
              {"data": {"hoverData": {"north goa district": {"registeredCount": 100 + q}, "south goa district": {"registeredCount": 50}}}})
        write(f"map/merchant/hover/country/india/state/goa/2026/{q}.json",
              {"data": {"hoverData": {"north goa district": {"registeredCount": 7}}}})
        write(f"aggregated/transaction/country/india/state/goa/2026/{q}.json",
              {"data": {"transactionData": [{"name": t, "paymentInstruments": [{"type": "TOTAL", "count": c}]}
                                            for t, c in [("P2P", a), ("Retail", b), ("Utility", 0)]]}})
        write(f"map/transaction/hover/country/india/2026/{q}.json",
              {"data": {"hoverDataList": [{"name": "goa", "metric": [{"type": "TOTAL", "count": a + b, "amount": 0.0}]}]}})
    monkeypatch.setattr(pp, "PULSE", root)
    return root


def test_clean_district():
    assert pp.clean_district("Chhatrapati Sambhaji Nagar District ") == "chhatrapati sambhaji nagar"
    assert pp.clean_district("districtpur") == "districtpur"


def test_district_txn(fake_pulse):
    t = pp.parse_district_txn()
    assert len(t) == 4
    assert set(t.district) == {"north goa", "south goa"}
    assert list(t.period.unique()) == ["2026Q1", "2026Q2"]
    row = t[(t.district == "north goa") & (t.period == "2026Q2")].iloc[0]
    assert row.txn_count == 12 and row.txn_amount_inr == 1200.0


def test_registered_counts(fake_pulse):
    u = pp.parse_district_registered("user")
    m = pp.parse_district_registered("merchant")
    assert u.registered_users.sum() == (101 + 50) + (102 + 50)
    assert len(m) == 2 and (m.registered_merchants == 7).all()


def test_types_sum_to_state_total(fake_pulse):
    ty = pp.parse_state_txn_by_type()
    st = pp.parse_state_txn_totals()
    assert set(ty.txn_type) == {"P2P", "Retail", "Utility"}
    assert ty.groupby("quarter").txn_count.sum().tolist() == st.sort_values("quarter").state_txn_count.tolist()


def test_real_data_reconciles():
    """On the real processed data: districts add up to Pulse state totals in every quarter."""
    from config import PROCESSED
    chk = pd.read_csv(PROCESSED / "check_totals.csv")
    assert chk.district_vs_state_pct.abs().max() < 1e-9
    assert chk.types_vs_state_pct.abs().max() < 1e-9
