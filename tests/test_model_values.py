"""The Excel model must give the same numbers as the Python model.

Needs a recalculated workbook (`make excel` runs LibreOffice headless). Reads cached values with
data_only=True. If the file has never been recalculated, the tests are skipped with a message.
"""
import math

import openpyxl
import pandas as pd
import pytest

from assumptions import scenario
from config import CANDIDATES, PROCESSED, ROOT
from unit_economics import (arpu, city_pnl, contribution, ltv_to_cac, payback_churn_adjusted, pnl_summary, sizing,
                            upfront_cost)

XLSX = ROOT / "model" / "recalculated" / "UPI_City_Expansion_Model.xlsx"   # written by scripts/recalc_excel.py
CITIES = list(CANDIDATES)
BASE = scenario("Base")


@pytest.fixture(scope="module")
def wb():
    if not XLSX.exists():
        pytest.skip("model not built yet: run `make excel`")
    book = openpyxl.load_workbook(XLSX, data_only=True)
    if book["Unit_Economics"]["B10"].value is None:
        pytest.skip("workbook has no calculated values: run `make excel` (LibreOffice recalculation)")
    return book


def test_scenario_is_base(wb):
    assert wb["Scenario_Switch"]["C4"].value == "Base"
    assert wb["Scenario_Switch"]["C6"].value == 1


def test_unit_economics_match(wb):
    ue = wb["Unit_Economics"]
    assert ue["B10"].value == pytest.approx(arpu(BASE), abs=1e-6)
    assert ue["B12"].value == pytest.approx(contribution(BASE), abs=1e-6)
    assert ue["B17"].value == pytest.approx(upfront_cost(BASE), abs=1e-6)
    assert ue["C17"].value == pytest.approx(upfront_cost(BASE, BASE["metro_index"]), abs=1e-6)
    assert ue["B19"].value == pytest.approx(payback_churn_adjusted(BASE), abs=1e-6)
    assert ue["B21"].value == pytest.approx(ltv_to_cac(BASE), abs=1e-9)


@pytest.mark.parametrize("row,name", [(5, "Base"), (6, "Bull"), (7, "Bear")])
def test_sensitivity_scenarios_match(wb, row, name):
    ws = wb["Sensitivity"]
    assert ws.cell(row=row, column=1).value.startswith(name)
    assert ws.cell(row=row, column=19).value == pytest.approx(ltv_to_cac(scenario(name)), abs=1e-9)
    pb = payback_churn_adjusted(scenario(name))
    cell = ws.cell(row=row, column=20).value
    assert (cell == "Never") if math.isinf(pb) else cell == pytest.approx(pb, abs=1e-6)


def test_market_sizing_match(wb):
    ws = wb["Market_Sizing"]
    for i, city in enumerate(CITIES):
        z = sizing(CANDIDATES[city]["urban_pop_2011"], BASE)
        assert ws.cell(row=6 + i, column=1).value == city
        assert ws.cell(row=6 + i, column=3).value == pytest.approx(z["tam_shops"], rel=1e-9)
        assert ws.cell(row=6 + i, column=5).value == pytest.approx(z["som_shops"], rel=1e-9)


def test_city_pnl_match(wb):
    ws = wb["City_PnL_Y1"]
    for i, city in enumerate(CITIES):
        s = pnl_summary(city_pnl(city, CANDIDATES[city]["urban_pop_2011"], BASE))
        row = 6 + i
        assert ws.cell(row=row, column=1).value == city
        be = ws.cell(row=row, column=5).value
        assert (be == "Not in 24 months") if s["breakeven_month"] is None else be == s["breakeven_month"]
        assert ws.cell(row=row, column=6).value == pytest.approx(s["active_m24"], rel=1e-9)
        assert ws.cell(row=row, column=10).value * 1e5 == pytest.approx(s["cumulative_cash_m24"], rel=1e-9)
        assert ws.cell(row=row, column=11).value * 1e5 == pytest.approx(s["peak_cash_need"], rel=1e-9)


def test_scorecard_match(wb):
    ws = wb["City_Scorecard"]
    sc = pd.read_csv(PROCESSED / "scorecard.csv").set_index("city")
    for i in range(len(CITIES)):
        row = 13 + i
        city = ws.cell(row=row, column=1).value
        assert ws.cell(row=row, column=13).value == pytest.approx(sc.loc[city, "total_score"], abs=1e-9)
        assert ws.cell(row=row, column=14).value == sc.loc[city, "rank"]


def test_picks_match(wb):
    picks = pd.read_csv(PROCESSED / "decision.csv").query("pick").sort_values("total_score", ascending=False).city.tolist()
    assert [wb["Summary"].cell(row=r, column=2).value for r in (7, 8, 9)] == picks


def test_all_checks_pass(wb):
    assert str(wb["Checks"]["B4"].value).startswith("ALL")
