"""Cross-coin tail dependence of the pooled winner book (batch 76).

Coin split (batch 67) showed all three coins positive, but that
says nothing about whether their bad days coincide — if BTC, ETH
and HYPE worst days cluster, the pooled book's diversification
is thinnest exactly when it matters. Daily PnL by coin (pooled
dow+hammer closed trades split by coin, sum of net_pnl by UTC
exit date, zero-filled across every UTC calendar day the window
touches — 2026-03-14..2026-12-25, 287 days, first/last
partial). A coin's worst-decile day is daily PnL <= its 10th
percentile (linear interpolation). For each coin pair: joint
worst-decile rate vs the 0.01 independence expectation
(0.10 x 0.10) and the empirical tail-dependence ratio
(joint / 0.01). The product of the empirical marginal rates is
also reported, since ties at the threshold can move a marginal
off exactly 0.10. Diagnostic on one trade set, never
double-counted. Gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from strategies.winner_tail_dependence_coins import risk as R

__all__ = ["analyze", "summary_lines", "daily_pnl_by_coin",
           "worst_decile_threshold", "tail_stats"]


def _window_days(start_ms: int, end_ms: int) -> pd.DatetimeIndex:
    """UTC calendar days the [start_ms, end_ms) window touches."""
    start = pd.Timestamp(start_ms, unit="ms", tz="UTC").floor("D")
    last = pd.Timestamp(end_ms - 1, unit="ms", tz="UTC").floor("D")
    return pd.date_range(start, last, freq="D", tz="UTC")


def daily_pnl_by_coin(trades: pd.DataFrame, start_ms: int = R.START_MS,
                      end_ms: int = R.END_MS) -> pd.DataFrame:
    """Closed-trade net PnL by UTC exit date and coin, zero-filled."""
    idx = _window_days(start_ms, end_ms)
    coins = list(R.COINS)
    if len(trades) and "coin" in trades.columns:
        coins += sorted(set(trades["coin"].astype(str)) - set(coins))
    frame = pd.DataFrame(0.0, index=idx, columns=coins)
    if len(trades) and "exit_t" in trades.columns:
        days = pd.to_datetime(trades["exit_t"], unit="ms",
                              utc=True).dt.floor("D")
        grouped = trades.groupby([days, trades["coin"].astype(str)]
                                 )["net_pnl"].sum().unstack(fill_value=0.0)
        frame = frame.add(grouped.reindex(index=idx, columns=coins,
                                          fill_value=0.0), fill_value=0.0)
    return frame


def worst_decile_threshold(daily_net) -> float:
    """10th percentile of daily PnL (linear interpolation)."""
    x = np.asarray(daily_net, dtype=float)
    if not len(x):
        return 0.0
    return float(np.quantile(x, R.TAIL_QUANTILE))


def tail_stats(frame: pd.DataFrame) -> dict:
    days = int(len(frame))
    per_coin, worst = {}, {}
    for coin in frame.columns:
        x = frame[coin].to_numpy(float)
        threshold = worst_decile_threshold(x)
        mask = x <= threshold
        worst[coin] = mask
        per_coin[str(coin)] = {
            "threshold_usd": threshold,
            "worst_days": int(mask.sum()),
            "worst_rate": float(mask.mean()) if days else 0.0,
            "total_net_pnl_usd": float(x.sum()),
            "daily_mean_usd": float(x.mean()) if days else 0.0,
            "daily_std_usd": float(x.std(ddof=1)) if days > 1 else 0.0,
            "active_days": int((x != 0).sum()),
            "worst_day_usd": float(x.min()) if days else 0.0,
        }
    pairs = {}
    for a, b in itertools.combinations(frame.columns, 2):
        joint_days = int((worst[a] & worst[b]).sum())
        joint_rate = float(joint_days / days) if days else 0.0
        marginal_product = (per_coin[str(a)]["worst_rate"]
                            * per_coin[str(b)]["worst_rate"])
        pairs[f"{a}-{b}"] = {
            "joint_days": joint_days,
            "joint_rate": joint_rate,
            "independence_rate": R.INDEPENDENCE_RATE,
            "expected_joint_days": R.INDEPENDENCE_RATE * days,
            "tail_dependence_ratio": joint_rate / R.INDEPENDENCE_RATE,
            "marginal_product_rate": float(marginal_product),
            "ratio_vs_marginal_product": (
                joint_rate / marginal_product if marginal_product > 0
                else None),
            "conditional_rate_b_given_a": (
                joint_days / per_coin[str(a)]["worst_days"]
                if per_coin[str(a)]["worst_days"] else None),
            "conditional_rate_a_given_b": (
                joint_days / per_coin[str(b)]["worst_days"]
                if per_coin[str(b)]["worst_days"] else None),
        }
    max_pair = max(pairs, key=lambda k: pairs[k]["joint_rate"],
                   default=None)
    return {"days": days, "per_coin": per_coin, "pairs": pairs,
            "max_pair": max_pair,
            "max_joint_rate": (pairs[max_pair]["joint_rate"]
                               if max_pair else None),
            "max_tail_dependence_ratio": (
                pairs[max_pair]["tail_dependence_ratio"]
                if max_pair else None)}


def analyze(trades: pd.DataFrame, start_ms: int = R.START_MS,
            end_ms: int = R.END_MS) -> dict:
    n = int(len(trades))
    frame = daily_pnl_by_coin(trades, start_ms, end_ms)
    stats = tail_stats(frame)
    max_joint = stats["max_joint_rate"]
    passes = bool(n >= R.GATE_MIN_TRADES and max_joint is not None
                  and max_joint <= R.GATE_MAX_JOINT_RATE)
    gate = {"max_pair": stats["max_pair"],
            "max_joint_rate": max_joint,
            "max_tail_dependence_ratio":
                stats["max_tail_dependence_ratio"],
            "independence_rate": R.INDEPENDENCE_RATE,
            "gate_max_joint_rate": R.GATE_MAX_JOINT_RATE,
            "gate_max_ratio": R.GATE_MAX_RATIO,
            "min_trades": R.GATE_MIN_TRADES, "passes": passes}
    if n < R.GATE_MIN_TRADES:
        gate["reason"] = "too few trades"
    return {"trades": n, "days": stats["days"],
            "total_net_pnl_usd": float(frame.to_numpy(float).sum()),
            "per_coin": stats["per_coin"], "pairs": stats["pairs"],
            "max_pair": stats["max_pair"],
            "max_joint_rate": max_joint,
            "max_tail_dependence_ratio":
                stats["max_tail_dependence_ratio"],
            "gate": gate}


def summary_lines(a: dict) -> list:
    lines = []
    for coin in sorted(a["per_coin"]):
        c = a["per_coin"][coin]
        lines.append(
            f"TAILDEP {coin} net=${c['total_net_pnl_usd']:.2f} "
            f"active={c['active_days']} "
            f"decileThr=${c['threshold_usd']:.2f} "
            f"worstDays={c['worst_days']} ({c['worst_rate']:.3f})")
    for pair in sorted(a["pairs"]):
        p = a["pairs"][pair]
        lines.append(
            f"TAILDEP {pair} jointDays={p['joint_days']} "
            f"jointRate={p['joint_rate']:.4f} "
            f"indep={p['independence_rate']:.4f} "
            f"ratio={p['tail_dependence_ratio']:.2f}x "
            f"margProd={p['marginal_product_rate']:.4f}")
    lines.append(f"TAILDEP maxPair={a['max_pair']} "
                 f"maxJointRate={a['max_joint_rate']:.4f} "
                 f"maxRatio={a['max_tail_dependence_ratio']:.2f}x")
    return lines
