import math

import pytest

from assumptions import ESTAB_PER_1000, SCENARIOS, scenario
from unit_economics import (arpu, city_pnl, contribution, ltv, ltv_to_cac, payback_churn_adjusted, payback_simple,
                            pnl_summary, sizing, upfront_cost)

BASE = scenario("Base")


def test_arpu_by_hand():
    # 99 + 0.15 x 149 + 0.04 x 50,000 x 2% / 12
    assert arpu(BASE) == pytest.approx(99 + 22.35 + 40 / 12)
    assert contribution(BASE) == pytest.approx(arpu(BASE) - 30)


def test_upfront_and_payback():
    assert upfront_cost(BASE) == 1000 + 700 - 199
    assert payback_simple(BASE) == pytest.approx(1501 / contribution(BASE))
    assert payback_churn_adjusted(BASE) > payback_simple(BASE)


def test_payback_never_when_churn_too_high():
    assert math.isinf(payback_churn_adjusted(BASE, churn=0.2))


def test_ltv_cap_and_limit():
    a = dict(BASE, churn=1e-9)
    assert ltv(a) == pytest.approx(contribution(a) * 36, rel=1e-6)
    c, ch = contribution(BASE), BASE["churn"]
    assert ltv(BASE) == pytest.approx(c * (1 - (1 - ch) ** 36) / ch)


def test_scenarios_are_ordered():
    vals = {s: ltv_to_cac(scenario(s)) for s in SCENARIOS}
    assert vals["Bear"] < vals["Base"] < vals["Bull"]


def test_sizing_chain():
    z = sizing(1_000_000, BASE)
    assert z["tam_shops"] == pytest.approx(1_000_000 * ESTAB_PER_1000 / 1000 * 0.3541 * 1.03 ** 13)
    assert z["sam_shops"] == pytest.approx(z["tam_shops"] * 0.8)
    assert z["som_shops"] == pytest.approx(z["sam_shops"] * 0.05)


def test_pnl_never_exceeds_som_and_adds_up():
    p = city_pnl("Surat", 4_849_246, BASE)
    som = sizing(4_849_246, BASE)["som_shops"]
    assert p.active_merchants.max() <= som + 1e-6
    assert p.cumulative_cash.iloc[-1] == pytest.approx(p.net_cash.sum())
    assert len(p) == 24 and p.month.tolist() == list(range(1, 25))
    s = pnl_summary(p)
    assert s["peak_cash_need"] >= 0


def test_metro_costs_more():
    a = city_pnl("Hyderabad", 4_849_246, BASE)
    b = city_pnl("Surat", 4_849_246, BASE)
    assert a.fixed_cost.iloc[1] == pytest.approx(b.fixed_cost.iloc[1] * BASE["metro_index"])
