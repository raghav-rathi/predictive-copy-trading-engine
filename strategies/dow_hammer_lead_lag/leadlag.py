"""Lead-lag cross-correlation, dow vs hammer daily PnL (batch 69).

Pearson rho at lags -5..+5 days on zero-filled union calendar.
Diagnostic only. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.dow_hammer_lead_lag import risk as R

__all__ = ["analyze", "summary_lines", "cross_corr"]


def cross_corr(a, b, lag):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if lag > 0:
        a, b = a[:-lag], b[lag:]
    elif lag < 0:
        a, b = a[-lag:], b[:lag]
    if len(a) < 3 or a.std() == 0 or b.std() == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def _daily(trades, slug):
    sub = trades[trades["underlying"] == slug]
    if not len(sub):
        return pd.Series(dtype=float)
    days = pd.to_datetime(sub["exit_t"], unit="ms", utc=True).dt.floor("D")
    return sub.groupby(days)["net_pnl"].sum()


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) and "underlying" in trades and "exit_t" in trades:
        dow = _daily(trades, "day_of_week_effect")
        ham = _daily(trades, "hammer")
        idx = pd.date_range(min(dow.index.min(), ham.index.min()),
                            max(dow.index.max(), ham.index.max()),
                            freq="D", tz="UTC")
        dow = dow.reindex(idx, fill_value=0.0).to_numpy(float)
        ham = ham.reindex(idx, fill_value=0.0).to_numpy(float)
    else:
        dow = ham = np.array([])
    rhos = {f"lag_{lag:+d}": cross_corr(dow, ham, lag) for lag in R.LAGS}
    lagged = {k: v for k, v in rhos.items() if k != "lag_+0"}
    max_lag = max(lagged, key=lambda k: abs(lagged[k])) if lagged else None
    max_abs = abs(lagged[max_lag]) if max_lag else 0.0
    contemp = rhos.get("lag_+0", 0.0)
    ok_var = bool(len(dow) and dow.std() > 0 and ham.std() > 0)
    gate = {"contemporaneous_rho": contemp,
            "max_abs_lagged_rho": max_abs, "argmax_lag": max_lag,
            "max_abs_rho": R.GATE_MAX_ABS_RHO,
            "passes": bool(ok_var and max_abs <= R.GATE_MAX_ABS_RHO
                           and abs(contemp) <= R.GATE_MAX_ABS_RHO)}
    if not ok_var:
        gate["reason"] = "zero daily variance in a book"
    return {"trades": int(len(trades)), "days": int(len(dow)),
            "dow_active_days": int((dow != 0).sum()) if len(dow) else 0,
            "hammer_active_days": int((ham != 0).sum()) if len(ham) else 0,
            "rhos": rhos, "gate": gate}


def summary_lines(a: dict) -> list:
    rho = " ".join(f"{k}={v:+.3f}" for k, v in a["rhos"].items())
    return [f"LEADLAG days={a['days']} dowActive={a['dow_active_days']} "
            f"hamActive={a['hammer_active_days']}",
            f"LEADLAG {rho}",
            f"LEADLAG maxLagged={a['gate']['argmax_lag']} "
            f"|rho|={a['gate']['max_abs_lagged_rho']:.3f}"]
