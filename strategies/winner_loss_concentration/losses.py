"""Loss-side concentration of the pooled winner book (batch 69).

Mirror of winner_pnl_concentration on the loss side: worst-first
cumulative share of gross losses, trades-to-half, Gini/HHI over
loss magnitudes, net ex-worst. Diagnostic only, never a filter.
Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_loss_concentration import risk as R

__all__ = ["analyze", "summary_lines", "gini", "herfindahl"]


def gini(values) -> float:
    x = np.sort(np.asarray(values, dtype=float))
    x = x[x > 0]
    if len(x) == 0 or x.sum() == 0:
        return 0.0
    n = len(x)
    idx = np.arange(1, n + 1)
    return float((2.0 * (idx * x).sum()) / (n * x.sum()) - (n + 1) / n)


def herfindahl(values) -> float:
    x = np.asarray(values, dtype=float)
    x = x[x > 0]
    if len(x) == 0 or x.sum() == 0:
        return 0.0
    shares = x / x.sum()
    return float((shares ** 2).sum())


def _to(sorted_mag, target):
    if target <= 0 or len(sorted_mag) == 0:
        return None
    hit = np.nonzero(np.cumsum(sorted_mag) >= target - 1e-9)[0]
    return int(hit[0] + 1) if len(hit) else None


def analyze(trades: pd.DataFrame) -> dict:
    net = trades["net_pnl"].to_numpy(float) if len(trades) else np.array([])
    total = float(net.sum()) if len(net) else 0.0
    losses = np.sort(-net[net < 0])[::-1] if len(net) else np.array([])
    gross_losses = float(losses.sum()) if len(losses) else 0.0
    cum = np.cumsum(losses) if len(losses) else np.array([])

    def share(k):
        if not len(losses) or gross_losses == 0:
            return 0.0
        return float(cum[min(k, len(losses)) - 1] / gross_losses)

    worst_k = {f"worst_{k}": {"trades": int(min(k, len(losses))),
                              "loss_usd": float(cum[min(k, len(losses)) - 1]) if len(losses) else 0.0,
                              "share_of_gross_losses": share(k)}
               for k in R.WORST_K}
    to_half = _to(losses, 0.5 * gross_losses)
    gate = {"worst10_share": worst_k["worst_10"]["share_of_gross_losses"],
            "max_worst10_share": R.GATE_MAX_WORST10_SHARE,
            "trades_to_half_gross_losses": to_half,
            "min_trades_to_half": R.GATE_MIN_TRADES_TO_HALF,
            "gross_losses_usd": gross_losses,
            "passes": bool(gross_losses > 0
                           and worst_k["worst_10"]["share_of_gross_losses"] <= R.GATE_MAX_WORST10_SHARE
                           and to_half is not None
                           and to_half >= R.GATE_MIN_TRADES_TO_HALF)}
    if gross_losses <= 0:
        gate["reason"] = "no losing trades"
    return {"trades": int(len(net)), "total_net_pnl_usd": total,
            "losing_trades": int(len(losses)),
            "gross_losses_usd": gross_losses,
            "worst_trade_usd": float(net.min()) if len(net) else 0.0,
            "worst_k": worst_k,
            "trades_to_half_gross_losses": to_half,
            "trades_to_full_gross_losses": _to(losses, gross_losses),
            "gini_losses": gini(losses), "hhi_losses": herfindahl(losses),
            "effective_losses": (1.0 / herfindahl(losses)) if herfindahl(losses) > 0 else 0.0,
            "net_ex_worst": {f"ex_worst_{k}": float(total + (cum[min(k, len(losses)) - 1] if len(losses) else 0.0))
                             for k in (5, 10, 20)},
            "gate": gate}


def summary_lines(a: dict) -> list:
    lines = [f"LOSS {label}: trades={s['trades']} loss=${s['loss_usd']:.2f} "
             f"share={100 * s['share_of_gross_losses']:.1f}%"
             for label, s in a["worst_k"].items()]
    lines.append(f"LOSS to_half={a['trades_to_half_gross_losses']} "
                 f"to_full={a['trades_to_full_gross_losses']} "
                 f"gini={a['gini_losses']:.3f} eff={a['effective_losses']:.1f}/"
                 f"{a['losing_trades']} gross_losses=${a['gross_losses_usd']:.2f} "
                 f"worst=${a['worst_trade_usd']:.2f}")
    return lines
