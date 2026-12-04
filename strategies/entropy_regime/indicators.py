"""Permutation entropy regime filter (Bandt & Pompe 2002) indicators.

Normalized permutation entropy over a rolling 60-bar window of
log returns, ordinal patterns of order m=4 (24 patterns). Low
entropy = ordered / structured returns (a clean trend regime);
high entropy = random returns. The entropy gates EMA trend
entries: trade only while the market is structured.

Pattern IDs use the Lehmer (factorial number system) code of
the rank tuple: for ranks p0..p3, d0 = #{k>0: p_k < p_0},
d1 = #{k>1: p_k < p_1}, d2 = (p_3 < p_2), id = 6*d0 + 2*d1 + d2.
Ties in returns are broken by position (stable argsort).

Rolling pattern counts come from one-hot encoding the pattern
IDs and taking a cumulative-sum difference -- no per-bar Python
loop over the window. A 60-bar return window holds 57 patterns
(60 - 4 + 1); normalized entropy is

    PE = -sum(p * ln p) / ln(24),  p = counts / 57,

in [0, 1]: 0 when every window shows the same pattern (e.g. a
perfectly monotonic run), 1 when all 24 patterns are equally
likely (white noise).

Columns:

    logret   -- log returns (0 on bar 0)
    pe       -- normalized permutation entropy (NaN until 60
                returns / 57 patterns are available, bar 59)
    ema_12   -- EMA(12) of close
    ema_26   -- EMA(26) of close
    atr      -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i
only.
"""

import numpy as np
import pandas as pd

from strategies import base as B

PE_WINDOW = 60
ORDER = 4
N_PATTERNS = 24  # 4!
EMA_FAST = 12
EMA_SLOW = 26
ATR_N = 14
PE_ENTER = 0.75
PE_EXIT = 0.85


def pattern_ids(returns) -> np.ndarray:
    """Ordinal-pattern ID (0..23) of each 4-return window ending at bar i.

    Returns an int array with -1 where no full window exists (bars 0-2).
    """
    r = np.asarray(returns, dtype=float)
    n = len(r)
    pid = np.full(n, -1, dtype=int)
    if n < ORDER:
        return pid
    sw = np.lib.stride_tricks.sliding_window_view(r, ORDER)
    # sw[k] = returns [k, k+1, k+2, k+3], ending at bar k+3.
    order = np.argsort(sw, axis=1, kind="stable")
    ranks = np.empty_like(order)
    rows = np.arange(len(sw))[:, None]
    ranks[rows, order] = np.arange(ORDER)
    p0, p1, p2, p3 = ranks[:, 0], ranks[:, 1], ranks[:, 2], ranks[:, 3]
    d0 = (p1 < p0).astype(int) + (p2 < p0).astype(int) + (p3 < p0).astype(int)
    d1 = (p2 < p1).astype(int) + (p3 < p1).astype(int)
    d2 = (p3 < p2).astype(int)
    pid[ORDER - 1:] = 6 * d0 + 2 * d1 + d2
    return pid


def permutation_entropy(returns, window: int = PE_WINDOW,
                        order: int = ORDER) -> pd.Series:
    """Normalized permutation entropy over a rolling `window` of returns.

    PE on bar i uses the patterns of the `window` returns ending at
    bar i (window - order + 1 patterns). NaN until enough patterns.
    """
    r = pd.Series(np.asarray(returns, dtype=float))
    n = len(r)
    pe = np.full(n, np.nan)
    n_pat = window - order + 1
    if n < window:
        return pd.Series(pe, index=r.index, name="pe")
    pid = pattern_ids(r.to_numpy())
    # One-hot (n x 24) then cumsum difference = rolling pattern counts.
    onehot = np.zeros((n, N_PATTERNS), dtype=float)
    valid = pid >= 0
    onehot[np.arange(n)[valid], pid[valid]] = 1.0
    cs = np.vstack([np.zeros((1, N_PATTERNS)), np.cumsum(onehot, axis=0)])
    # Patterns in the window ending at bar i are pid[i-n_pat+1 .. i];
    # counts[i] = cs[i+1] - cs[i-n_pat+1]. First i with all rows valid
    # is i = window - 1 (pid valid from bar 3, n_pat = window - 3).
    idx = np.arange(window - 1, n)
    counts = cs[idx + 1] - cs[idx - n_pat + 1]
    p = counts / n_pat
    with np.errstate(divide="ignore", invalid="ignore"):
        terms = np.where(p > 0, p * np.log(p), 0.0)
    ent = -terms.sum(axis=1) / np.log(N_PATTERNS)
    pe[window - 1:] = ent
    return pd.Series(pe, index=r.index, name="pe")


def add_indicators(df: pd.DataFrame, pe_window: int = PE_WINDOW,
                   order: int = ORDER, ema_fast: int = EMA_FAST,
                   ema_slow: int = EMA_SLOW,
                   atr_n: int = ATR_N) -> pd.DataFrame:
    df = df.copy()
    df["logret"] = np.log(df["c"] / df["c"].shift(1)).fillna(0.0)
    df["pe"] = permutation_entropy(df["logret"], window=pe_window, order=order)
    df["ema_12"] = B.ema(df["c"], ema_fast)
    df["ema_26"] = B.ema(df["c"], ema_slow)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
