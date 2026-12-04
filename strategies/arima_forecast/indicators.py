"""ARIMA(5,1,0) forecast-direction indicators (Box-Jenkins).

The AR part is fit with numpy OLS on log returns -- no
statsmodels dependency (it is not installed in this environment).
Rolling window 500 bars, refit every 24 bars, 1-step-ahead
forecast of the next log return:

    r_t = c + phi1*r_{t-1} + ... + phi5*r_{t-5} + eps

The forecast stored on bar i predicts r_{i+1} and uses only
returns through bar i, so it is causal. Between refits the
latest coefficients are reused but the forecast always uses
the 5 most recent returns.

Honest caveat (the tildalice finding, documented in README):
an ARIMA forecast mostly tracks the last value -- the model
is a weak directional filter, not a price predictor. That is
why the spec pairs the forecast with an EMA(50) trend
confirmation and a small dead-band (+/-0.0005).

Columns:

    logret   -- log returns (0 on bar 0)
    arima_fc -- 1-step-ahead forecast of the next log return
                (NaN until the first fit at bar `window`)
    ema_50   -- EMA(50) of close
    atr      -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i
only. Refits are vectorized OLS (lstsq on a ~495x6 design);
forecasts between refits are one matrix multiply per segment.
"""

import numpy as np
import pandas as pd

from strategies import base as B

WINDOW = 500
REFIT_EVERY = 24
ORDER = 5
EMA_N = 50
ATR_N = 14
FC_LONG = 0.0005
FC_SHORT = -0.0005


def fit_ar(y: np.ndarray, order: int = ORDER) -> np.ndarray:
    """OLS fit of AR(order) with intercept on a 1-D return array.

    Returns coef [c, phi1, ..., phi_order]. Uses only the values
    passed in; the caller is responsible for the window.
    """
    y = np.asarray(y, dtype=float)
    n = len(y)
    if n <= order:
        return np.zeros(order + 1)
    # Design rows: y[t] ~ [1, y[t-1], ..., y[t-order]]
    idx = np.arange(order, n)
    X = np.empty((len(idx), order + 1), dtype=float)
    X[:, 0] = 1.0
    for j in range(1, order + 1):
        X[:, j] = y[idx - j]
    # Ridge-regularized normal equations (tiny lambda): the design
    # is near-singular on near-constant return windows (a steady
    # trend makes all five lag columns almost identical), where
    # plain SVD-based lstsq can fail to converge. The lambda is
    # 1e-8 of the mean diagonal scale -- far too small to bias the
    # fit, large enough to keep the system solvable.
    xtx = X.T @ X
    lam = 1e-8 * max(1.0, float(np.mean(np.diag(xtx))))
    xtx[np.diag_indices_from(xtx)] += lam
    try:
        return np.linalg.solve(xtx, X.T @ y[idx])
    except np.linalg.LinAlgError:
        coef, *_ = np.linalg.lstsq(X, y[idx], rcond=None)
        return coef


def forecast_from_coef(coef: np.ndarray, recent: np.ndarray) -> float:
    """1-step forecast from coef and the `order` most recent returns.

    ``recent`` is most-recent-first: [r_i, r_{i-1}, ..., r_{i-order+1}].
    """
    coef = np.asarray(coef, dtype=float)
    recent = np.asarray(recent, dtype=float)
    return float(coef[0] + np.dot(coef[1:], recent))


def arima_forecast(returns: pd.Series, window: int = WINDOW,
                   refit_every: int = REFIT_EVERY,
                   order: int = ORDER) -> pd.Series:
    """Rolling AR(order) 1-step-ahead forecast of log returns.

    Forecast on bar i predicts r_{i+1} from returns through bar i.
    Refit at bars window, window + refit_every, ... on the trailing
    `window` returns. NaN before the first fit.
    """
    r = returns.to_numpy(dtype=float)
    n = len(r)
    fc = np.full(n, np.nan)
    if n <= window:
        return pd.Series(fc, index=returns.index, name="arima_fc")
    # Sliding windows of `order` consecutive returns.
    sw = np.lib.stride_tricks.sliding_window_view(r, order)
    # sw[k] = [r[k], ..., r[k+order-1]]; for bar b the forecast needs
    # [r[b], r[b-1], ..., r[b-order+1]] = sw[b-order+1][::-1].
    i = window
    while i < n:
        coef = fit_ar(r[i - window:i + 1], order=order)
        seg_end = min(i + refit_every, n)
        rows = sw[i - order + 1:seg_end - order + 1][:, ::-1]
        fc[i:seg_end] = coef[0] + rows @ coef[1:]
        i = seg_end
    return pd.Series(fc, index=returns.index, name="arima_fc")


def add_indicators(df: pd.DataFrame, window: int = WINDOW,
                   refit_every: int = REFIT_EVERY,
                   order: int = ORDER, ema_n: int = EMA_N,
                   atr_n: int = ATR_N) -> pd.DataFrame:
    df = df.copy()
    df["logret"] = np.log(df["c"] / df["c"].shift(1)).fillna(0.0)
    df["arima_fc"] = arima_forecast(df["logret"], window=window,
                                    refit_every=refit_every, order=order)
    df["ema_50"] = B.ema(df["c"], ema_n)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
