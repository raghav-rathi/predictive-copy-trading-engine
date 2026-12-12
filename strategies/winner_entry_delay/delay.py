"""Winner entry-delay core: shift entry signals later, exits intact.

Batch 63 latency-robustness audit of the two registry winners
(day_of_week_effect, hammer). No signal logic of its own: the
runner imports the underlyings' indicators/signals and the
cascade_filter_v2 cost-model risk configs, then applies the one
manipulation defined here — entry-signal columns shifted +k bars
(k = 1, 2, 4) with exit columns, stops, trails, max-hold and
sizing untouched, full backtest rerun per delay.

Gate (pre-registered in CALIBRATION.md): PASS only if the +2-bar
delay retains >= 50% of baseline net AND stays net-positive,
combined book, maker-haircut 9bp RT costs.

Paper only.
"""

import numpy as np
import pandas as pd

START_MS = 1773525600000
END_MS = 1797084000000  # exclusive; 2026-12-12 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
ENTRY_COLS = ("long_entry", "short_entry")
EXIT_COLS = ("long_exit", "short_exit")
DELAYS = (0, 1, 2, 4)
GATE_DELAY = 2
GATE_MIN_RETENTION = 0.50


def shift_entry_signals(df: pd.DataFrame, k: int) -> pd.DataFrame:
    """Shift ONLY the entry-signal columns by k bars (k > 0 = later).

    Exit columns are returned bit-identical. False-filled at the
    exposed edge, entries shifted past the end dropped, no
    wraparound. k must be >= 0: a negative "delay" would be
    lookahead, not latency, and is refused rather than simulated.
    """
    if k < 0:
        raise ValueError(f"entry delay must be >= 0 bars, got {k}")
    df = df.copy()
    n = len(df)
    for col in ENTRY_COLS:
        src = df[col].fillna(False).to_numpy(bool)
        out = np.zeros(n, dtype=bool)
        if k == 0:
            out[:] = src
        elif k < n:
            out[k:] = src[:n - k]
        df[col] = out
    return df


def retention(delayed: dict, baseline: dict) -> dict:
    """Net/expectancy/trade retention of a delayed book vs baseline.

    Ratios are None when the baseline denominator is <= 0 (net,
    expectancy) or 0 (trades): retention of nothing is undefined,
    and the gate treats a non-positive baseline as automatic FAIL.
    """
    def ratio(num, den):
        return float(num / den) if den and den > 0 else None

    return {
        "net_retention": ratio(delayed["net_pnl_usd"], baseline["net_pnl_usd"]),
        "expectancy_retention": ratio(delayed["expectancy_usd"],
                                      baseline["expectancy_usd"]),
        "trade_retention": ratio(delayed["trades"], baseline["trades"]),
        "net_delta_usd": float(delayed["net_pnl_usd"] - baseline["net_pnl_usd"]),
        "expectancy_delta_usd": float(delayed["expectancy_usd"]
                                      - baseline["expectancy_usd"]),
    }


def evaluate_gate(delayed: dict, baseline: dict) -> dict:
    """Pre-registered gate: both conditions required (CALIBRATION.md)."""
    ret = retention(delayed, baseline)
    cond_retention = bool(ret["net_retention"] is not None
                          and ret["net_retention"] >= GATE_MIN_RETENTION)
    cond_positive = bool(delayed["net_pnl_usd"] > 0)
    return {
        "gate_delay_bars": GATE_DELAY,
        "baseline_net_usd": float(baseline["net_pnl_usd"]),
        "delayed_net_usd": float(delayed["net_pnl_usd"]),
        "net_retention": ret["net_retention"],
        "net_retention_ge_50pct": cond_retention,
        "delayed_net_positive": cond_positive,
        "passes": bool(cond_retention and cond_positive),
    }
