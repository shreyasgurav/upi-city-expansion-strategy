import numpy as np
import pandas as pd
import pytest

from forecast import backtest, ets_forecast, mape, naive, seasonal_naive


def series(n=24, growth=0.05, season=(1.0, 1.05, 0.95, 1.1), noise=0.0, seed=0):
    rng = np.random.default_rng(seed)
    idx = [str(p) for p in pd.period_range("2020Q1", periods=n, freq="Q")]
    v = [100 * (1 + growth) ** i * season[i % 4] * (1 + noise * rng.standard_normal()) for i in range(n)]
    return pd.Series(v, index=idx)


def test_mape():
    assert mape([100, 200], [110, 180]) == pytest.approx(10.0)


def test_baselines():
    s = series(8)
    assert (naive(s, 3) == s.iloc[-1]).all()
    assert seasonal_naive(s, 4).tolist() == s.iloc[-4:].tolist()


def test_hw_beats_baselines_on_trending_seasonal_series():
    b = backtest(series(24, noise=0.01), holdout=4)
    assert b["best"] == "holt_winters"
    # the damped trend under-shoots pure compound growth a little, by design
    assert b["mape"]["holt_winters"] < 10


def test_intervals_contain_forecast():
    f = ets_forecast(series(20, noise=0.02), 4)
    assert (f.lo95 <= f.lo80).all() and (f.lo80 <= f.forecast).all()
    assert (f.forecast <= f.hi80).all() and (f.hi80 <= f.hi95).all()
    assert f.index.tolist() == ["2025Q1", "2025Q2", "2025Q3", "2025Q4"]
