"""Cascade placebo core: count-matched random-veto placebos.

Batch 60's cascade_filter_v2 dir3 rule beat no-filter by ~$108 and
blanket6 by ~$47 combined — noise-sized margins. This unit asks
whether vetoing the specific entries dir3 vetoes beats vetoing the
same NUMBER of randomly chosen entries (matched per underlying,
per coin, per side). Full backtest reruns per draw, so knock-on
effects (a vetoed entry frees the book for a later signal) apply
to placebos exactly as they apply to the real rule.

Gate (pre-registered in CALIBRATION.md): PASS only if dir3's
combined net improvement over no-filter exceeds the 95th
percentile of the 200-draw random-veto improvement distribution,
haircut cost model. The blanket6 count-matched placebo is context.

Paper only. Cascade definition and dir3/blanket6 rules are imported
unchanged from cascade_filter_v2.
"""

import math

import numpy as np
import pandas as pd

START_MS = 1773525600000
END_MS = 1796911200000  # exclusive; last bar 2026-12-10 13:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
VARIANTS = ("none", "blanket6", "dir3")

N_DRAWS = 200
DIR3_SEED = 61011
BLANKET6_SEED = 61012


def veto_counts(df: pd.DataFrame, variant: str) -> dict:
    """Raw entry signals the variant vetoes, per side.

    df must carry raw long_entry/short_entry plus the
    cascade_filter_v2 indicator columns.
    """
    long_e = df["long_entry"].fillna(False).to_numpy(bool)
    short_e = df["short_entry"].fillna(False).to_numpy(bool)
    if variant == "none":
        return {"long": 0, "short": 0}
    if variant == "blanket6":
        blocked = df["stand_aside"].fillna(False).to_numpy(bool)
        return {"long": int((long_e & blocked).sum()),
                "short": int((short_e & blocked).sum())}
    if variant == "dir3":
        bl = df["stand_aside_dir_long"].fillna(False).to_numpy(bool)
        bs = df["stand_aside_dir_short"].fillna(False).to_numpy(bool)
        return {"long": int((long_e & bl).sum()),
                "short": int((short_e & bs).sum())}
    raise ValueError(f"unknown variant {variant!r}; expected one of {VARIANTS}")


def apply_random_veto(df: pd.DataFrame, counts: dict, rng: np.random.Generator) -> pd.DataFrame:
    """Veto exactly counts[side] randomly chosen raw entries per side.

    Only removes entries; never adds one, never touches exits.
    """
    df = df.copy()
    for side, col in (("long", "long_entry"), ("short", "short_entry")):
        entries = df[col].fillna(False).to_numpy(bool)
        idx = np.flatnonzero(entries)
        k = int(counts.get(side, 0))
        if k < 0 or k > len(idx):
            raise ValueError(f"veto count {k} for {side} exceeds {len(idx)} entries")
        if k:
            veto = rng.choice(idx, size=k, replace=False)
            entries = entries.copy()
            entries[veto] = False
        df[col] = entries.astype(bool)
    df["long_exit"] = df["long_exit"].fillna(False).astype(bool)
    df["short_exit"] = df["short_exit"].fillna(False).astype(bool)
    return df


def distribution_summary(values, observed: float) -> dict:
    """Placebo distribution vs the observed (real) value."""
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"n": 0, "observed": float(observed)}
    below = int((v < observed).sum())
    ties = int((v == observed).sum())
    return {
        "n": int(len(v)),
        "observed": float(observed),
        "mean": float(v.mean()),
        "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0,
        "p05": float(np.percentile(v, 5)),
        "p25": float(np.percentile(v, 25)),
        "p50": float(np.percentile(v, 50)),
        "p75": float(np.percentile(v, 75)),
        "p95": float(np.percentile(v, 95)),
        "max": float(v.max()),
        "min": float(v.min()),
        "percentile_rank": float((below + 0.5 * ties) / len(v) * 100.0),
        "empirical_p_ge": float((1 + int((v >= observed).sum())) / (len(v) + 1)),
        "frac_placebo_positive": float((v > 0).mean()),
    }


def _profit_factor(pnls: np.ndarray) -> float:
    gross_win = float(pnls[pnls > 0].sum())
    gross_loss = float(-pnls[pnls <= 0].sum())
    if gross_loss > 0:
        return gross_win / gross_loss
    return float("inf") if gross_win > 0 else 0.0


def combine_results(pairs) -> dict:
    """Combine (timestamps, BacktestResult) pairs into one summary.

    Equity curves summed on the union of timestamps (each run
    starts at $10k); trade stats pool all closed trades.
    """
    curves, trades_list = [], []
    for t, res in pairs:
        eq = res.equity.copy()
        eq.index = np.asarray(t)
        curves.append(eq)
        if len(res.trades):
            trades_list.append(res.trades)
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(10_000.0)
    rets = summed.pct_change().fillna(0.0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(8760)) if rets.std() > 0 else 0.0
    dd = (summed - summed.cummax()) / summed.cummax()
    if trades_list:
        trades = pd.concat(trades_list, ignore_index=True)
    else:
        trades = pd.DataFrame({"net_pnl": pd.Series(dtype=float),
                               "gross_pnl": pd.Series(dtype=float),
                               "fees_usd": pd.Series(dtype=float)})
    net = trades["net_pnl"].to_numpy(float)
    n = len(net)
    return {
        "trades": int(n),
        "win_rate": float((net > 0).mean()) if n else 0.0,
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "sharpe": sharpe,
        "max_dd_pct": float(dd.min() * 100),
        "expectancy_usd": float(net.mean()) if n else 0.0,
        "profit_factor": _profit_factor(net),
        "end_equity": float(summed.iloc[-1]),
    }


def evaluate_gate(real_improvement: float, placebo_p95: float) -> dict:
    """Pre-registered gate: real improvement must clear placebo p95."""
    passes = bool(real_improvement > placebo_p95)
    return {"real_improvement_gt_placebo_p95": passes, "passes": passes}
