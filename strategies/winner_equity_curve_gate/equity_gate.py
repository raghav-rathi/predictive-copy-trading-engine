"""Causal equity-curve filter on the pooled winners (batch 66).

At each entry, trailing realized net of the last N candidate
trades closed before that entry (exit_t <= entry_t; shadow book
of all candidates, taken or skipped — see CALIBRATION.md for
why taken-only is absorbing). Skip if trailing net < 0; gate
inactive until MIN_CLOSED trades have closed. Primary N=20,
sensitivities 10/30. Gate pre-registered in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_coin_split.coin_split import trade_metrics
from strategies.winner_equity_curve_gate import risk as R

__all__ = ["analyze", "summary_lines", "apply_gate", "max_dd_usd"]


def max_dd_usd(trades: pd.DataFrame) -> float:
    """Trade-level max DD: exit-order cumulative net on $60k base."""
    if len(trades) == 0:
        return 0.0
    tr = trades.sort_values("exit_t")
    equity = R.BASE_EQUITY_USD + np.concatenate(
        [[0.0], np.cumsum(tr["net_pnl"].to_numpy(float))])
    return float((np.maximum.accumulate(equity) - equity).max())


def apply_gate(trades: pd.DataFrame, trailing: int = R.PRIMARY_TRAILING,
               min_closed: int = R.MIN_CLOSED, shadow: bool = True):
    """Return (taken_mask, n_gated_decisions) in entry order.

    Causal: a trade's gate decision uses only trades with
    exit_t <= its entry_t. Shadow pool counts every candidate's
    realized outcome; taken-only pool (shadow=False) counts only
    taken trades and can lock out permanently.
    """
    tr = trades.sort_values(["entry_t", "underlying", "coin"],
                            kind="mergesort").reset_index(drop=True)
    entry = tr["entry_t"].to_numpy(np.int64)
    exit_ = tr["exit_t"].to_numpy(np.int64)
    net = tr["net_pnl"].to_numpy(float)
    taken = np.ones(len(tr), dtype=bool)
    decisions = 0
    for i in range(len(tr)):
        closed = np.where(exit_ <= entry[i])[0]
        if not shadow:
            closed = closed[taken[closed]]
        if len(closed) < min_closed:
            continue
        # Last `trailing` closed, ordered by exit time.
        closed = closed[np.argsort(exit_[closed], kind="mergesort")]
        decisions += 1
        if net[closed[-trailing:]].sum() < 0:
            taken[i] = False
    return tr, taken, decisions


def _variant(trades: pd.DataFrame, trailing: int, shadow: bool) -> dict:
    tr, taken, decisions = apply_gate(trades, trailing, shadow=shadow)
    gated, skipped = tr[taken], tr[~taken]
    ungated_net = float(tr["net_pnl"].sum())
    gated_m, ungated_m = trade_metrics(gated), trade_metrics(tr)
    return {
        "trailing": trailing,
        "pool": "shadow" if shadow else "taken_only",
        "gated_decisions": int(decisions),
        "taken": gated_m,
        "skipped": trade_metrics(skipped),
        "gated_max_dd_usd": max_dd_usd(gated),
        "net_retention": (gated_m["net_pnl_usd"] / ungated_net
                          if ungated_net > 0 else None),
        "expectancy_uplift_usd": (gated_m["expectancy_usd"]
                                  - ungated_m["expectancy_usd"]),
    }


def analyze(trades: pd.DataFrame) -> dict:
    if len(trades) == 0:
        return {"gate": {"passes": False, "reason": "no trades"}}
    ungated = trade_metrics(trades)
    primary = _variant(trades, R.PRIMARY_TRAILING, shadow=True)
    retention = primary["net_retention"]
    gate = {
        "primary_trailing": R.PRIMARY_TRAILING,
        "gated_expectancy_usd": primary["taken"]["expectancy_usd"],
        "ungated_expectancy_usd": ungated["expectancy_usd"],
        "expectancy_improves": bool(
            primary["taken"]["expectancy_usd"] > ungated["expectancy_usd"]),
        "net_retention": retention,
        "min_retention": R.GATE_MIN_RETENTION,
        "retention_ok": bool(retention is not None
                             and retention >= R.GATE_MIN_RETENTION),
    }
    gate["passes"] = bool(gate["expectancy_improves"]
                          and gate["retention_ok"])
    return {
        "pooled_ungated": ungated,
        "ungated_max_dd_usd": max_dd_usd(trades),
        "primary_shadow_trailing20": primary,
        "sensitivities": {
            f"shadow_trailing{n}": _variant(trades, n, shadow=True)
            for n in R.SENSITIVITY_TRAILING
        },
        "taken_only_trailing20_lockout_check": _variant(
            trades, R.PRIMARY_TRAILING, shadow=False),
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    u, p = a["pooled_ungated"], a["primary_shadow_trailing20"]
    lines = [
        f"ungated trades={u['trades']} net=${u['net_pnl_usd']:.2f} "
        f"exp=${u['expectancy_usd']:.2f} PF={u['profit_factor']:.2f} "
        f"maxDD=${a['ungated_max_dd_usd']:.2f}",
        f"gated20 taken={p['taken']['trades']} skipped={p['skipped']['trades']} "
        f"net=${p['taken']['net_pnl_usd']:.2f} "
        f"exp=${p['taken']['expectancy_usd']:.2f} "
        f"PF={p['taken']['profit_factor']:.2f} "
        f"maxDD=${p['gated_max_dd_usd']:.2f} "
        f"retention={p['net_retention']:.3f} "
        f"skippedNet=${p['skipped']['net_pnl_usd']:.2f}",
    ]
    for label, v in a["sensitivities"].items():
        lines.append(f"SENS {label}: taken={v['taken']['trades']} "
                     f"net=${v['taken']['net_pnl_usd']:.2f} "
                     f"exp=${v['taken']['expectancy_usd']:.2f} "
                     f"retention={v['net_retention']:.3f}")
    lock = a["taken_only_trailing20_lockout_check"]
    lines.append(f"LOCKOUT taken-only: taken={lock['taken']['trades']} "
                 f"net=${lock['taken']['net_pnl_usd']:.2f}")
    return lines
