"""Rolling profit-factor stability of the pooled winner book (batch 70).

Is the pooled dow+hammer PF ~1.57 a stable property of the trade
stream or carried by one lucky stretch? Rolling 60-trade windows
(step 10, exit order): PF distribution (median / p10 / min), share
of windows with PF > 1, PF by exit-order quarter, and PF after
deleting the top-5 wins (ex-post, diagnostic only).

Caveat, stated wherever the numbers are reported: step 10 < window
60, so consecutive windows share 50 of 60 trades. The windows are
heavily dependent — the share/median describe smoothness of the
stream, they are NOT independent trials and carry no binomial
significance. Diagnostic only, never a filter. Gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_pf_stability import risk as R

__all__ = ["analyze", "summary_lines", "profit_factor"]

DEPENDENCE_NOTE = (
    "Rolling windows overlap (60-trade window, step 10: neighbours "
    "share 50/60 trades), so window PFs are dependent samples, not "
    "independent trials; share/median measure stream smoothness, "
    "not statistical significance."
)


def profit_factor(net) -> float:
    """Gross wins / |gross losses|; inf if wins and no losses,
    0.0 if no wins (including empty / all-zero)."""
    x = np.asarray(net, dtype=float)
    wins = float(x[x > 0].sum()) if len(x) else 0.0
    losses = float(-x[x < 0].sum()) if len(x) else 0.0
    if losses == 0.0:
        return float("inf") if wins > 0 else 0.0
    return wins / losses


def _pf_json(pf: float):
    """inf -> None for strict JSON (flagged separately by caller)."""
    return None if pf == float("inf") else float(pf)


def _ordered_net(trades: pd.DataFrame) -> np.ndarray:
    """Net PnL in exit order (exit_t, then entry_t as tiebreak)."""
    if not len(trades):
        return np.array([])
    cols = [c for c in ("exit_t", "entry_t") if c in trades.columns]
    df = trades.sort_values(cols, kind="mergesort") if cols else trades
    return df["net_pnl"].to_numpy(float)


def analyze(trades: pd.DataFrame) -> dict:
    net = _ordered_net(trades)
    n = int(len(net))
    overall_pf = profit_factor(net)

    starts = list(range(0, n - R.WINDOW_TRADES + 1, R.STEP_TRADES)) \
        if n >= R.WINDOW_TRADES else []
    window_pfs = [profit_factor(net[s:s + R.WINDOW_TRADES])
                  for s in starts]
    finite = np.array([p for p in window_pfs if np.isfinite(p)])
    n_inf = int(sum(1 for p in window_pfs if p == float("inf")))
    if window_pfs:
        arr = np.array(window_pfs)
        median_pf = float(np.median(arr))
        # p10 over finite windows only if any inf present (inf sits
        # at the top, so low percentiles are unaffected in rank
        # terms only approximately; flagged via n_inf_windows).
        p10_pf = float(np.percentile(arr, 10)) if not n_inf else \
            float(np.percentile(finite, 10)) if len(finite) else float("inf")
        min_pf = float(arr.min())
        share_gt_1 = float(np.mean(arr > 1.0))
    else:
        median_pf = p10_pf = min_pf = None
        share_gt_1 = 0.0

    quarters = []
    for i, idx in enumerate(np.array_split(np.arange(n), 4)) if n else []:
        seg = net[idx]
        quarters.append({
            "quarter": i + 1, "trades": int(len(seg)),
            "net_pnl_usd": float(seg.sum()),
            "profit_factor": _pf_json(profit_factor(seg)),
            "pf_is_inf": bool(profit_factor(seg) == float("inf")),
        })

    k = min(R.EX_TOP_WINS, int((net > 0).sum())) if n else 0
    if k:
        top_idx = np.argsort(net)[::-1][:k]
        ex_net = np.delete(net, top_idx)
        ex_pf = profit_factor(ex_net)
        ex_top = {"removed_wins": int(k),
                  "removed_usd": float(net[top_idx].sum()),
                  "net_pnl_usd": float(ex_net.sum()),
                  "profit_factor": _pf_json(ex_pf),
                  "pf_is_inf": bool(ex_pf == float("inf"))}
    else:
        ex_top = {"removed_wins": 0, "removed_usd": 0.0,
                  "net_pnl_usd": float(net.sum()) if n else 0.0,
                  "profit_factor": _pf_json(overall_pf),
                  "pf_is_inf": bool(overall_pf == float("inf"))}

    gate = {"share_windows_pf_gt_1": share_gt_1,
            "min_share_pf_gt_1": R.GATE_MIN_SHARE_PF_GT_1,
            "median_window_pf": _pf_json(median_pf)
            if median_pf is not None else None,
            "median_pf_is_inf": bool(median_pf == float("inf")),
            "min_median_pf": R.GATE_MIN_MEDIAN_PF,
            "n_windows": len(window_pfs),
            "passes": bool(window_pfs
                           and share_gt_1 >= R.GATE_MIN_SHARE_PF_GT_1
                           and median_pf is not None
                           and median_pf >= R.GATE_MIN_MEDIAN_PF)}
    if not window_pfs:
        gate["reason"] = (f"fewer than {R.WINDOW_TRADES} trades "
                          f"(n={n}); no rolling windows")

    return {"trades": n,
            "total_net_pnl_usd": float(net.sum()) if n else 0.0,
            "winning_trades": int((net > 0).sum()) if n else 0,
            "losing_trades": int((net < 0).sum()) if n else 0,
            "overall_profit_factor": _pf_json(overall_pf),
            "overall_pf_is_inf": bool(overall_pf == float("inf")),
            "window_trades": R.WINDOW_TRADES,
            "step_trades": R.STEP_TRADES,
            "dependence_note": DEPENDENCE_NOTE,
            "rolling": {
                "n_windows": len(window_pfs),
                "n_inf_windows": n_inf,
                "window_starts": starts,
                "window_pfs": [_pf_json(p) for p in window_pfs],
                "median_pf": _pf_json(median_pf)
                if median_pf is not None else None,
                "median_pf_is_inf": bool(median_pf == float("inf")),
                "p10_pf": _pf_json(p10_pf) if p10_pf is not None else None,
                "min_pf": _pf_json(min_pf) if min_pf is not None else None,
                "share_pf_gt_1": share_gt_1,
            },
            "quarters_exit_order": quarters,
            "ex_top_wins": ex_top,
            "gate": gate}


def _fmt(pf, is_inf=False):
    return "inf" if is_inf or pf is None and is_inf else \
        (f"{pf:.2f}" if pf is not None else "n/a")


def summary_lines(a: dict) -> list:
    r = a["rolling"]
    lines = [f"PF overall={_fmt(a['overall_profit_factor'], a['overall_pf_is_inf'])} "
             f"trades={a['trades']} net=${a['total_net_pnl_usd']:.2f}",
             f"PF rolling {a['window_trades']}tr/step{a['step_trades']}: "
             f"windows={r['n_windows']} median={_fmt(r['median_pf'], r['median_pf_is_inf'])} "
             f"p10={_fmt(r['p10_pf'])} min={_fmt(r['min_pf'])} "
             f"share>1={100 * r['share_pf_gt_1']:.1f}%"]
    lines.append("PF quarters(exit order): " + " ".join(
        f"Q{q['quarter']}={_fmt(q['profit_factor'], q['pf_is_inf'])}"
        f"(${q['net_pnl_usd']:.0f})" for q in a["quarters_exit_order"]))
    e = a["ex_top_wins"]
    lines.append(f"PF ex-top-{e['removed_wins']}-wins="
                 f"{_fmt(e['profit_factor'], e['pf_is_inf'])} "
                 f"net=${e['net_pnl_usd']:.2f} "
                 f"(removed ${e['removed_usd']:.2f})")
    lines.append("NOTE: " + a["dependence_note"])
    return lines
