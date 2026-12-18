"""Fee burden of the pooled winner book (batch 69).

Fees vs gross / gross wins, net retention, and the fee multiple
that would erase net. Diagnostic only. Gate in CALIBRATION.md.
Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from strategies.winner_fee_share import risk as R

__all__ = ["analyze", "summary_lines"]


def _stats(net, gross, fees):
    gross_wins = float(gross[gross > 0].sum()) if len(gross) else 0.0
    return {"trades": int(len(net)),
            "net_usd": float(net.sum()), "gross_usd": float(gross.sum()),
            "fees_usd": float(fees.sum()), "gross_wins_usd": gross_wins,
            "fee_share_of_gross": float(fees.sum() / gross.sum()) if gross.sum() else 0.0,
            "fee_share_of_gross_wins": float(fees.sum() / gross_wins) if gross_wins else 0.0,
            "net_retention": float(net.sum() / gross.sum()) if gross.sum() else 0.0,
            "fee_per_trade_usd": float(fees.mean()) if len(fees) else 0.0,
            "fee_multiple_to_erase_net": float(gross.sum() / fees.sum()) if fees.sum() else 0.0}


def analyze(trades: pd.DataFrame) -> dict:
    net = trades["net_pnl"].to_numpy(float) if len(trades) else np.array([])
    gross = trades["gross_pnl"].to_numpy(float) if len(trades) else np.array([])
    fees = trades["fees_usd"].to_numpy(float) if len(trades) else np.array([])
    pooled = _stats(net, gross, fees)
    per = {}
    if len(trades) and "underlying" in trades:
        for slug, grp in trades.groupby("underlying"):
            per[str(slug)] = _stats(grp["net_pnl"].to_numpy(float),
                                    grp["gross_pnl"].to_numpy(float),
                                    grp["fees_usd"].to_numpy(float))
    gate = {"fee_share_of_gross_wins": pooled["fee_share_of_gross_wins"],
            "max_fee_share_gross_wins": R.GATE_MAX_FEE_SHARE_GROSS_WINS,
            "fee_multiple_to_erase_net": pooled["fee_multiple_to_erase_net"],
            "min_fee_multiple": R.GATE_MIN_FEE_MULTIPLE,
            "passes": bool(pooled["gross_usd"] > 0
                           and pooled["fee_share_of_gross_wins"] <= R.GATE_MAX_FEE_SHARE_GROSS_WINS
                           and pooled["fee_multiple_to_erase_net"] >= R.GATE_MIN_FEE_MULTIPLE)}
    if pooled["gross_usd"] <= 0:
        gate["reason"] = "pooled gross <= 0"
    return {"trades": pooled["trades"], "pooled": pooled,
            "per_underlying": per, "gate": gate}


def summary_lines(a: dict) -> list:
    p = a["pooled"]
    lines = [f"FEE pooled: gross=${p['gross_usd']:.2f} fees=${p['fees_usd']:.2f} "
             f"net=${p['net_usd']:.2f} fee/gross={100 * p['fee_share_of_gross']:.1f}% "
             f"fee/grossWins={100 * p['fee_share_of_gross_wins']:.1f}% "
             f"retention={100 * p['net_retention']:.1f}% "
             f"fee/trade=${p['fee_per_trade_usd']:.2f} multiple={p['fee_multiple_to_erase_net']:.2f}x"]
    for slug, s in sorted(a["per_underlying"].items()):
        lines.append(f"FEE {slug}: fee/grossWins={100 * s['fee_share_of_gross_wins']:.1f}% "
                     f"multiple={s['fee_multiple_to_erase_net']:.2f}x net=${s['net_usd']:.2f}")
    return lines
