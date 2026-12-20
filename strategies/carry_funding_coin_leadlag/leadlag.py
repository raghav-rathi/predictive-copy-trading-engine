"""Cross-coin funding lead-lag for carry (batch 71).

If one coin's funding changes lead another's by hours, a
carry rotation could front-run the lagging coin's funding
regime. This unit cross-correlates hourly funding CHANGES
for BTC->ETH, BTC->HYPE, ETH->HYPE at lags -24..+24h.
Contemporaneous correlation is expected (common shocks);
only a lagged correlation is tradeable. Gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_coin_leadlag import risk as R
from strategies.carry_funding_coin_leadlag.funding_loader import load_aligned

__all__ = ["funding_changes", "cross_corr", "analyze_pair",
           "run_audit", "summary_lines"]


def funding_changes(t_ms, rates):
    """(t_of_change, diff) where consecutive hours are contiguous.

    Change at hour i is r[i] - r[i-1], timestamped t[i]; gaps
    produce no change observation.
    """
    t = np.asarray(t_ms, dtype=np.int64)
    r = np.asarray(rates, dtype=float)
    ok = np.diff(t) == R.HOUR_MS
    return t[1:][ok], np.diff(r)[ok]


def cross_corr(t_ms, x, y, lags=R.LAGS):
    """{lag: rho} for corr(x[t], y[t + lag hours]).

    Positive lag: x leads y. Pairs matched on exact timestamps.
    """
    t = np.asarray(t_ms, dtype=np.int64)
    pos = {int(v): i for i, v in enumerate(t)}
    out = {}
    for lag in lags:
        shift = lag * R.HOUR_MS
        a, b = [], []
        for i, v in enumerate(t):
            j = pos.get(int(v) + shift)
            if j is not None:
                a.append(x[i]); b.append(y[j])
        if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
            out[int(lag)] = 0.0
        else:
            out[int(lag)] = float(np.corrcoef(a, b)[0, 1])
    return out


def analyze_pair(label, t_ms, x_rates, y_rates):
    tx, dx = funding_changes(t_ms, x_rates)
    ty, dy = funding_changes(t_ms, y_rates)
    # Common change timestamps (both coins contiguous there).
    common = sorted(set(tx.tolist()) & set(ty.tolist()))
    px = {int(v): i for i, v in enumerate(tx)}
    py = {int(v): i for i, v in enumerate(ty)}
    t = np.asarray(common, dtype=np.int64)
    x = np.asarray([dx[px[int(v)]] for v in common])
    y = np.asarray([dy[py[int(v)]] for v in common])
    cc = cross_corr(t, x, y)
    lagged = {lag: rho for lag, rho in cc.items() if lag != 0}
    best_lag = max(lagged, key=lambda lag: lagged[lag])
    best_fwd_lag = max((lag for lag in lagged if lag > 0),
                       key=lambda lag: lagged[lag])
    return {
        "pair": label,
        "change_obs": int(len(t)),
        "contemporaneous_rho": cc[0],
        "rho_by_lag": {str(lag): cc[lag] for lag in sorted(cc)},
        "best_lagged": {"lag_hours": int(best_lag),
                        "rho": lagged[best_lag]},
        "best_forward_lag": {"lag_hours": int(best_fwd_lag),
                              "rho": lagged[best_fwd_lag]},
        "max_abs_lagged_rho":
            float(max(abs(v) for v in lagged.values())),
    }


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    idx = {c: i for i, c in enumerate(R.COINS)}
    pairs = {}
    for a, b in R.PAIRS:
        label = f"{a}->{b}"
        pairs[label] = analyze_pair(label, t, rates[:, idx[a]],
                                    rates[:, idx[b]])
    best = max(pairs.values(), key=lambda p: p["best_lagged"]["rho"])
    gate = {"best_lagged_rho": best["best_lagged"]["rho"],
            "best_pair": best["pair"],
            "best_lag_hours": best["best_lagged"]["lag_hours"],
            "min_lagged_rho": R.GATE_MIN_LAGGED_RHO,
            "passes": bool(best["best_lagged"]["rho"]
                           >= R.GATE_MIN_LAGGED_RHO)}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "pairs": pairs, "gate": gate,
            "verdict": "PASS" if gate["passes"] else "FAIL"}


def summary_lines(res):
    lines = []
    for label, p in res["pairs"].items():
        near = " ".join(f"{lag}:{p['rho_by_lag'][str(lag)]:.3f}"
                        for lag in (-24, -6, -1, 1, 6, 24))
        lines.append(
            f"LEADLAG {label}: rho0={p['contemporaneous_rho']:.3f} "
            f"bestLagged={p['best_lagged']['rho']:.3f}"
            f"@{p['best_lagged']['lag_hours']:+d}h "
            f"bestFwd={p['best_forward_lag']['rho']:.3f}"
            f"@+{p['best_forward_lag']['lag_hours']}h "
            f"maxAbsLagged={p['max_abs_lagged_rho']:.3f} [{near}]")
    return lines
