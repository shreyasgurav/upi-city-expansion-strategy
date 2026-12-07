"""Quarterly transaction forecast: Holt-Winters (exponential smoothing) with a holdout backtest.

Model: ETS with additive error, damped additive trend and additive seasonality (period 4), fitted
to log(transactions). On the log scale, "additive" means growth in percent, which suits a series
that grows about 20% a year. statsmodels' ETSModel gives prediction intervals directly.

Baselines it has to beat:
  naive           every future quarter = the last quarter we saw
  seasonal naive  every future quarter = the same quarter one year earlier
If Holt-Winters does not beat them on the holdout, we say so and do not use it for the plan.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.exponential_smoothing.ets import ETSModel


def mape(actual, pred) -> float:
    actual, pred = np.asarray(actual, float), np.asarray(pred, float)
    return float(np.mean(np.abs(pred - actual) / np.abs(actual)) * 100)


def naive(train: pd.Series, h: int) -> np.ndarray:
    return np.repeat(train.iloc[-1], h)


def seasonal_naive(train: pd.Series, h: int, m: int = 4) -> np.ndarray:
    last = train.iloc[-m:].to_numpy()
    return np.array([last[i % m] for i in range(h)])


def fit_ets(train: pd.Series):
    y = np.log(train.astype(float))
    y.index = pd.PeriodIndex(train.index, freq="Q")
    model = ETSModel(y, error="add", trend="add", damped_trend=True, seasonal="add", seasonal_periods=4)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return model.fit(disp=False, maxiter=2000)


def ets_forecast(train: pd.Series, h: int, alphas=(0.2, 0.05)) -> pd.DataFrame:
    """Point forecast (median on the original scale) and 80% / 95% intervals."""
    res = fit_ets(train)
    out = pd.DataFrame(index=[str(p) for p in pd.period_range(pd.Period(train.index[-1], "Q") + 1, periods=h, freq="Q")])
    pred = res.get_prediction(start=len(train), end=len(train) + h - 1)
    out["forecast"] = np.exp(pred.predicted_mean.to_numpy())
    for a in alphas:
        f = pred.summary_frame(alpha=a)
        lvl = int(round((1 - a) * 100))
        out[f"lo{lvl}"] = np.exp(f["pi_lower"].to_numpy())
        out[f"hi{lvl}"] = np.exp(f["pi_upper"].to_numpy())
    return out


def backtest(series: pd.Series, holdout: int = 4) -> dict:
    """Fit on everything except the last `holdout` quarters, then score all three methods on them."""
    train, test = series.iloc[:-holdout], series.iloc[-holdout:]
    hw = ets_forecast(train, holdout)
    preds = {"holt_winters": hw["forecast"].to_numpy(), "naive": naive(train, holdout),
             "seasonal_naive": seasonal_naive(train, holdout)}
    scores = {k: mape(test, v) for k, v in preds.items()}
    covered = float(np.mean((test.to_numpy() >= hw["lo95"].to_numpy()) & (test.to_numpy() <= hw["hi95"].to_numpy())))
    return {"mape": scores, "best": min(scores, key=scores.get), "pi95_coverage": covered,
            "test": test, "preds": preds, "hw": hw}
