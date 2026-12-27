"""Causal next-24h funding forecasts (batch 78).

At each hour i (after observing hour i's rate), three forecasts
of the mean hourly funding over hours i+1..i+24:
  (a) EWMA of hourly funding, halflife 24h (alpha = 1-0.5^(1/24),
      seeded at the first observed rate);
  (b) naive trailing-24h mean (hours i-23..i);
  (c) constant Hyperliquid default rate 1.25e-5/hr.
Scored by MAE/RMSE against the realized next-24h mean on every
hour where the trailing window is full, the future window is
full, and timestamps are contiguous across both. Basket = mean
of BTC/ETH/HYPE hourly rates; per-coin is sensitivity only.
Gate in CALIBRATION.md. Paper only, no trades.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_ewma_forecast import risk as R
from strategies.carry_funding_ewma_forecast.funding_loader import (
    load_aligned)

__all__ = ["ewma_series", "forecast_scores", "run_audit",
           "summary_lines"]


def ewma_alpha(halflife_hours: float = R.EWMA_HALFLIFE_HOURS) -> float:
    if halflife_hours <= 0:
        raise ValueError("halflife must be positive")
    return 1.0 - 0.5 ** (1.0 / halflife_hours)


def ewma_series(rates, halflife_hours: float = R.EWMA_HALFLIFE_HOURS):
    """Causal EWMA: out[i] uses rates[0..i] only, seeded rates[0]."""
    rates = np.asarray(rates, dtype=float)
    if len(rates) == 0:
        return np.array([])
    alpha = ewma_alpha(halflife_hours)
    out = np.empty(len(rates))
    out[0] = rates[0]
    for i in range(1, len(rates)):
        out[i] = alpha * rates[i] + (1.0 - alpha) * out[i - 1]
    return out


def _scores(errors: np.ndarray) -> dict:
    return {"mae": float(np.mean(np.abs(errors))),
            "rmse": float(np.sqrt(np.mean(errors ** 2))),
            "bias": float(np.mean(errors))}  # forecast - realized


def forecast_scores(rates, t_ms=None) -> dict:
    """MAE/RMSE/bias of the three causal forecasts for one series."""
    rates = np.asarray(rates, dtype=float)
    n = len(rates)
    h, w = R.HORIZON_HOURS, R.NAIVE_WINDOW_HOURS
    ewma = ewma_series(rates)
    csum = np.concatenate([[0.0], np.cumsum(rates)])
    idx = []
    for i in range(w - 1, n - h):
        if t_ms is not None:
            # Contiguous trailing window and future window.
            if int(t_ms[i]) - int(t_ms[i - w + 1]) != (w - 1) * R.HOUR_MS:
                continue
            if int(t_ms[i + h]) - int(t_ms[i]) != h * R.HOUR_MS:
                continue
        idx.append(i)
    idx = np.asarray(idx, dtype=int)
    if len(idx) == 0:
        return {"forecasts": 0}
    realized = (csum[idx + h + 1] - csum[idx + 1]) / h
    naive = (csum[idx + 1] - csum[idx + 1 - w]) / w
    return {
        "forecasts": int(len(idx)),
        "realized_mean": float(realized.mean()),
        "ewma": _scores(ewma[idx] - realized),
        "naive": _scores(naive - realized),
        "constant_default": _scores(
            np.full(len(idx), R.DEFAULT_RATE) - realized),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    per_coin = {R.COINS[j]: forecast_scores(rates[:, j], t)
                for j in range(len(R.COINS))}
    basket = forecast_scores(rates.mean(axis=1), t)
    passes = bool(basket.get("forecasts")
                  and basket["ewma"]["mae"] < basket["naive"]["mae"])
    gate = {"basket_ewma_mae": basket.get("ewma", {}).get("mae"),
            "basket_naive_mae": basket.get("naive", {}).get("mae"),
            "halflife_hours": R.EWMA_HALFLIFE_HOURS,
            "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)), "per_coin": per_coin,
            "basket": basket, "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def _line(name, s):
    if not s.get("forecasts"):
        return f"{name} no forecasts"
    return (f"{name} n={s['forecasts']} realized_mean="
            f"{s['realized_mean']:.3e} | EWMA MAE={s['ewma']['mae']:.3e} "
            f"RMSE={s['ewma']['rmse']:.3e} bias={s['ewma']['bias']:.3e} | "
            f"naive MAE={s['naive']['mae']:.3e} "
            f"RMSE={s['naive']['rmse']:.3e} bias={s['naive']['bias']:.3e} | "
            f"const MAE={s['constant_default']['mae']:.3e} "
            f"RMSE={s['constant_default']['rmse']:.3e} "
            f"bias={s['constant_default']['bias']:.3e}")


def summary_lines(res):
    lines = [_line(c, res["per_coin"][c]) for c in R.COINS]
    lines.append(_line("BASKET", res["basket"]))
    return lines
