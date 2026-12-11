"""Drawdown circuit breaker overlay on winner trades (batch 62).

Diagnostic overlay, NOT double-counted as a strategy: no signals of
its own. Inputs are the closed trades of the two registry winners
(day_of_week_effect, hammer) x BTC/ETH/HYPE under the maker-haircut
9bp RT cost model, pooled into one chronological stream by entry
time. The breaker halts NEW entries when realized portfolio equity
($60k start = 6 books x $10k, plus net PnL of trades already closed
by the candidate entry time) sits more than a threshold below its
running peak; entries are skipped for a cooldown, then trading
resumes with the peak reset to current realized equity (otherwise a
still-breached threshold would re-trigger forever with no trades
taken to recover). Trades already open when a halt starts still
close normally and count.

Context: batch 61's portfolio_overlay (inverse-vol + 10%/5%
drawdown throttle on daily returns) FAILED its gate. This unit is
the entry-level variant with tighter thresholds; it inherits that
prior, not a clean slate. Realized-equity drawdown understates
mark-to-market drawdown (open-position MTM excluded). Paper only.
"""

import numpy as np

START_MS = 1773525600000
END_MS = 1796997600000  # exclusive; 2026-12-11 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
START_EQUITY_USD = 60_000.0  # 6 books x $10k
THRESHOLDS = (0.02, 0.03, 0.05)
COOLDOWN_DAYS = (3, 7, 14)
DAY_MS = 86_400_000


def _max_dd_pct(equity_steps) -> float:
    """Max drawdown % (negative) over an equity step series incl. start."""
    eq = np.asarray(equity_steps, dtype=float)
    if len(eq) == 0:
        return 0.0
    peak = np.maximum.accumulate(eq)
    return float(((eq - peak) / peak).min() * 100.0)


def _stats(taken_mask, net_pnl, exit_t, start_equity=START_EQUITY_USD) -> dict:
    """Net / realized maxDD / counts for a taken-trade mask.

    Realized equity steps at each taken trade's exit time.
    """
    order = np.argsort(np.asarray(exit_t), kind="stable")
    taken = np.asarray(taken_mask, dtype=bool)
    steps = [start_equity]
    equity = start_equity
    for i in order:
        if taken[i]:
            equity += float(net_pnl[i])
            steps.append(equity)
    net = float(np.asarray(net_pnl, dtype=float)[taken].sum()) if taken.any() else 0.0
    return {
        "trades_taken": int(taken.sum()),
        "trades_skipped": int((~taken).sum()),
        "net_pnl_usd": net,
        "max_dd_pct": _max_dd_pct(steps),
        "end_equity_usd": float(steps[-1]),
    }


def baseline(entry_t, exit_t, net_pnl, start_equity=START_EQUITY_USD) -> dict:
    """No-breaker baseline: every trade taken."""
    return _stats(np.ones(len(net_pnl), dtype=bool), net_pnl, exit_t, start_equity)


def simulate_breaker(entry_t, exit_t, net_pnl, threshold: float,
                     cooldown_days: float, start_equity=START_EQUITY_USD,
                     window_end_ms: int = END_MS) -> dict:
    """Entry-level circuit breaker over a chronological trade stream.

    entry_t/exit_t/net_pnl are parallel arrays sorted by entry_t.
    Before each candidate entry, realized equity = start + net of
    taken trades with exit_t <= entry_t. If not halted and equity
    is more than `threshold` below the running peak, a halt starts
    at this entry time: this and later entries with
    entry_t < halt_start + cooldown are skipped. On resume the
    peak resets to then-current realized equity.
    """
    entry_t = np.asarray(entry_t, dtype=np.int64)
    exit_t = np.asarray(exit_t, dtype=np.int64)
    net_pnl = np.asarray(net_pnl, dtype=float)
    n = len(net_pnl)
    taken = np.zeros(n, dtype=bool)
    cooldown_ms = int(cooldown_days * DAY_MS)
    peak = float(start_equity)
    halt_until = None
    halt_start = None
    halts = 0
    halted_ms = 0

    def realized_equity(at_ms: int) -> float:
        closed = taken & (exit_t <= at_ms)
        return float(start_equity + net_pnl[closed].sum())

    for i in range(n):
        t = int(entry_t[i])
        if halt_until is not None and t < halt_until:
            continue  # skipped during cooldown
        if halt_until is not None and t >= halt_until:
            halted_ms += min(halt_until, window_end_ms) - halt_start
            halt_until = halt_start = None
            peak = realized_equity(t)  # fresh peak on resume
        equity = realized_equity(t)
        peak = max(peak, equity)
        if peak > 0 and (peak - equity) / peak > threshold:
            halts += 1
            halt_start = t
            halt_until = t + cooldown_ms
            continue  # triggering entry is skipped too
        taken[i] = True
    if halt_until is not None:
        halted_ms += min(halt_until, window_end_ms) - halt_start

    out = _stats(taken, net_pnl, exit_t, start_equity)
    out.update({
        "threshold": float(threshold),
        "cooldown_days": float(cooldown_days),
        "halts": int(halts),
        "time_halted_days": halted_ms / DAY_MS,
        "taken_mask": taken,
    })
    return out


def evaluate_gate(cells, baseline_net: float, baseline_max_dd_pct: float) -> dict:
    """Pre-registered gate (CALIBRATION.md).

    PASS only if some grid cell cuts maxDD by >= 30% relative
    (|cell DD| <= 0.7 * |baseline DD|) while retaining >= 80% of
    baseline net. `cells` are simulate_breaker dicts (mask optional).
    """
    qualifying = []
    for c in cells:
        dd_ok = abs(c["max_dd_pct"]) <= 0.70 * abs(baseline_max_dd_pct)
        net_ok = c["net_pnl_usd"] >= 0.80 * baseline_net if baseline_net > 0 else False
        if dd_ok and net_ok:
            qualifying.append({"threshold": c["threshold"],
                               "cooldown_days": c["cooldown_days"]})
    return {
        "any_cell_cuts_maxdd_30pct_and_retains_80pct_net": bool(qualifying),
        "qualifying_cells": qualifying,
        "passes": bool(qualifying),
    }
