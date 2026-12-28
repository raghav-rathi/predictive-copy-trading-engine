"""Conditional expectancy after wins/losses, pooled dow+hammer
(batch 79).

Trades are ordered chronologically by exit time (``exit_t``);
ties break by ``entry_t``, then ``underlying``, ``coin``, ``side``
(all ascending) so the sequence is fully deterministic. The pooled
sequence mixes six (strategy, coin) books whose trades overlap in
time, so "previous trade" is the previous close in that pooled
order, not a causal predecessor in the same book — a limitation
stated in CALIBRATION.md.

For each trade after the first, its net PnL is bucketed by the
previous trade(s): prev win (>0), prev loss (<0), two consecutive
losses, two consecutive wins, prev trade in the worst decile
(prev net PnL <= 10th percentile of all pooled net PnLs). Each
bucket reports n, expectancy (mean net PnL) and win rate. The
after-loss minus after-win expectancy difference gets a Welch
two-sample t-test (unequal variances; p from the t distribution
via the regularized incomplete beta function, no scipy) and a
seeded two-sided permutation test (labels shuffled, difference
in means). Diagnostic only; gate in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategies.winner_conditional_expectancy_after_loss import risk as R

__all__ = ["order_trades", "conditional_slices", "welch_t_test",
           "permutation_test", "analyze", "summary_lines"]

ORDER_COLS = ["exit_t", "entry_t", "underlying", "coin", "side"]


def order_trades(trades: pd.DataFrame) -> pd.DataFrame:
    """Chronological by exit_t; deterministic tie-breaking."""
    if not len(trades):
        return trades.reset_index(drop=True)
    cols = [c for c in ORDER_COLS if c in trades.columns]
    return (trades.sort_values(cols, kind="mergesort")
            .reset_index(drop=True))


def _slice(x: np.ndarray) -> dict:
    n = int(len(x))
    return {"n": n,
            "expectancy_usd": float(x.mean()) if n else None,
            "win_rate": float((x > 0).mean()) if n else None,
            "net_pnl_usd": float(x.sum()) if n else 0.0}


def conditional_slices(pnls) -> dict:
    """Next-trade slices conditioned on previous trade(s).

    ``pnls`` is the exit-time-ordered net PnL sequence. A zero-PnL
    previous trade is neither a win nor a loss (excluded from both
    single-prev slices and breaks consecutive streaks).
    """
    x = np.asarray(pnls, dtype=float)
    if len(x) < 2:
        empty = _slice(np.array([]))
        return {"after_win": empty, "after_loss": dict(empty),
                "after_two_losses": dict(empty),
                "after_two_wins": dict(empty),
                "after_worst_decile": dict(empty),
                "worst_decile_threshold_usd": None}
    prev, nxt = x[:-1], x[1:]
    thresh = float(np.quantile(x, R.WORST_DECILE_Q))
    out = {
        "after_win": _slice(nxt[prev > 0]),
        "after_loss": _slice(nxt[prev < 0]),
        "after_worst_decile": _slice(nxt[prev <= thresh]),
        "worst_decile_threshold_usd": thresh,
    }
    if len(x) >= 3:
        p2, p1, n2 = x[:-2], x[1:-1], x[2:]
        out["after_two_losses"] = _slice(n2[(p2 < 0) & (p1 < 0)])
        out["after_two_wins"] = _slice(n2[(p2 > 0) & (p1 > 0)])
    else:
        out["after_two_losses"] = _slice(np.array([]))
        out["after_two_wins"] = _slice(np.array([]))
    return out


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function."""
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < 1e-300:
        d = 1e-300
    d = 1.0 / d
    h = d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-14:
            break
    return h


def _regularized_beta(x: float, a: float, b: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _t_two_sided_p(t: float, df: float) -> float:
    """P(|T_df| >= |t|) via the incomplete beta relation."""
    x = df / (df + t * t)
    return _regularized_beta(x, df / 2.0, 0.5)


def welch_t_test(a, b) -> dict:
    """Welch t-test of mean(a) - mean(b), two-sided."""
    x, y = np.asarray(a, float), np.asarray(b, float)
    na, nb = len(x), len(y)
    if na < 2 or nb < 2:
        return {"diff_usd": None, "t": None, "df": None, "p_value": None,
                "n_a": int(na), "n_b": int(nb)}
    va, vb = x.var(ddof=1) / na, y.var(ddof=1) / nb
    diff = float(x.mean() - y.mean())
    if va + vb <= 0:
        return {"diff_usd": diff, "t": None, "df": None, "p_value": None,
                "n_a": int(na), "n_b": int(nb)}
    t = diff / math.sqrt(va + vb)
    df = (va + vb) ** 2 / (va ** 2 / (na - 1) + vb ** 2 / (nb - 1))
    return {"diff_usd": diff, "t": float(t), "df": float(df),
            "p_value": float(_t_two_sided_p(t, df)),
            "n_a": int(na), "n_b": int(nb)}


def permutation_test(a, b, n_permutations: int = R.N_PERMUTATIONS,
                     seed: int = R.PERMUTATION_SEED) -> dict:
    """Seeded two-sided permutation test on mean(a) - mean(b)."""
    x, y = np.asarray(a, float), np.asarray(b, float)
    na = len(x)
    if na == 0 or len(y) == 0 or n_permutations <= 0:
        return {"diff_usd": None, "p_value": None,
                "n_permutations": int(n_permutations), "seed": int(seed)}
    pooled = np.concatenate([x, y])
    obs = float(x.mean() - y.mean())
    rng = np.random.default_rng(seed)
    extreme = 0
    for _ in range(int(n_permutations)):
        perm = rng.permutation(pooled)
        d = perm[:na].mean() - perm[na:].mean()
        if abs(d) >= abs(obs):
            extreme += 1
    # +1 smoothing: observed arrangement counts as one draw.
    p = (extreme + 1) / (int(n_permutations) + 1)
    return {"diff_usd": obs, "p_value": float(p),
            "n_permutations": int(n_permutations), "seed": int(seed)}


def analyze(trades: pd.DataFrame,
            n_permutations: int = R.N_PERMUTATIONS,
            seed: int = R.PERMUTATION_SEED) -> dict:
    ordered = order_trades(trades)
    n = int(len(ordered))
    x = ordered["net_pnl"].to_numpy(float) if n else np.array([])
    slices = conditional_slices(x)
    if n >= 2:
        prev, nxt = x[:-1], x[1:]
        after_loss, after_win = nxt[prev < 0], nxt[prev > 0]
    else:
        after_loss = after_win = np.array([])
    welch = welch_t_test(after_loss, after_win)
    perm = permutation_test(after_loss, after_win,
                            n_permutations=n_permutations, seed=seed)
    exp_loss = slices["after_loss"]["expectancy_usd"]
    passes = bool(slices["after_loss"]["n"] >= R.GATE_MIN_AFTER_LOSS_N
                  and exp_loss is not None and exp_loss >= 0.0)
    out = {
        "trades": n,
        "net_pnl_usd": float(x.sum()) if n else 0.0,
        "expectancy_usd": float(x.mean()) if n else 0.0,
        "win_rate": float((x > 0).mean()) if n else 0.0,
        "ordering": "exit_t asc, ties entry_t/underlying/coin/side asc",
        "slices": slices,
        "after_loss_minus_after_win": {
            "welch_t_test": welch,
            "permutation_test": perm,
        },
        "gate": {"after_loss_expectancy_usd": exp_loss,
                 "after_loss_n": slices["after_loss"]["n"],
                 "min_after_loss_n": R.GATE_MIN_AFTER_LOSS_N,
                 "passes": passes},
    }
    if slices["after_loss"]["n"] < R.GATE_MIN_AFTER_LOSS_N:
        out["gate"]["reason"] = "too few after-loss trades"
    return out


def summary_lines(a: dict) -> list:
    def fmt(v, spec=".2f"):
        return "None" if v is None else format(v, spec)
    s = a["slices"]
    lines = [f"COND pooled n={a['trades']} net=${a['net_pnl_usd']:.2f} "
             f"exp=${a['expectancy_usd']:.2f} "
             f"win%={100 * a['win_rate']:.1f} "
             f"worst-decile thresh="
             f"${fmt(s['worst_decile_threshold_usd'])}"]
    for name in ("after_win", "after_loss", "after_two_wins",
                 "after_two_losses", "after_worst_decile"):
        sl = s[name]
        win = ("None" if sl["win_rate"] is None
               else f"{100 * sl['win_rate']:.1f}")
        lines.append(f"  {name}: n={sl['n']} "
                     f"exp=${fmt(sl['expectancy_usd'])} win%={win} "
                     f"net=${sl['net_pnl_usd']:.2f}")
    d = a["after_loss_minus_after_win"]
    w, p = d["welch_t_test"], d["permutation_test"]
    lines.append(
        f"  after-loss minus after-win diff=${fmt(w['diff_usd'])} "
        f"Welch t={fmt(w['t'], '.3f')} df={fmt(w['df'], '.1f')} "
        f"p={fmt(w['p_value'], '.4f')} | permutation "
        f"({p['n_permutations']} draws, seed {p['seed']}) "
        f"p={fmt(p['p_value'], '.4f')}")
    return lines
