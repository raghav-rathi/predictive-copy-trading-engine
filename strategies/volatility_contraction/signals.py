"""Volatility Contraction Pattern signals: Minervini VCP, long only.

Mark Minervini, Trade Like a Stock Market Wizard (2013).
A base forms in a stock already in a Stage 2 uptrend
(closing above a RISING 50 EMA) as 2-3 successive
pullbacks, each shallower than the prior:

    pullback depth d = (swing high - pullback low) / swing high
    contraction: d2 < 0.8 x d1 AND ATR at the second
        pullback low < ATR at the first pullback low
    (a third contraction, if it forms, must satisfy the
    same test against the second: d3 < 0.8 x d2 and
    ATR3 < ATR2)

    long_entry = close above the base high (last swing
        high) with volume > 1.3 x its 20-bar average,
        while the 50 EMA is still rising.
    long_exit  = close below the base low (last
        contraction low), frozen at the breakout bar
        and carried forward (column `vcp_stop_level`).

Swing detection (causal): a swing high at bar j is a
bar whose high is the max of h[j-3..j+3] and strictly
above h[j-1]; it is only KNOWN at bar j+3, when the
three confirming bars have closed. Swing lows are
symmetric. The base state machine therefore only ever
uses swings confirmed by bar i when deciding anything
at bar i -- no lookahead. The breakout consumes the
base: after a breakout the state machine resets, so a
base can only fire once.

Implementation choices (documented, not tuned to PnL;
see CALIBRATION.md):

- Pullbacks must hold (within 1%) above the rising
  50 EMA: the brief's "base off a rising 50 EMA".
  A pullback low more than 1% below the EMA50
  invalidates the anchor.
- The first pullback must be at least 1% deep (d1 >=
  0.01): without a floor, 1h noise wiggles qualify as
  "pullbacks" and every micro-range becomes a base.
- A pending base goes stale 240 bars after its last
  contraction low; a breakout after that is not a VCP
  breakout.
- A close below the pending base low, or a swing high
  above the base high that closes below it (failed
  breakout wick), invalidates / re-anchors the base.

Signal columns are boolean, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

from strategies.base import crossed_below

EMA_N = 50
VOL_MULT = 1.3
CONTRACTION_RATIO = 0.8
SWING_LAG = 3
EMA_HOLD = 0.99
MIN_PULLBACK_PCT = 0.01
MAX_BASE_AGE_BARS = 240
RISE_LOOKBACK = 10


def _rising(ema: np.ndarray, i: int, lookback: int = RISE_LOOKBACK) -> bool:
    if i < lookback:
        return False
    a, b = ema[i], ema[i - lookback]
    return bool(np.isfinite(a) and np.isfinite(b) and a > b)


def _detect_bases(
    h: np.ndarray,
    l: np.ndarray,
    c: np.ndarray,
    v: np.ndarray,
    ema50: np.ndarray,
    atr14: np.ndarray,
    vol_ma20: np.ndarray,
    contraction_ratio: float = CONTRACTION_RATIO,
    ema_hold: float = EMA_HOLD,
    min_pullback_pct: float = MIN_PULLBACK_PCT,
    max_base_age_bars: int = MAX_BASE_AGE_BARS,
    vol_mult: float = VOL_MULT,
):
    """Causal sweep. Returns (pending_high, pending_low,
    formed_bar, breakout): per-bar arrays; pending_* are
    NaN when no base is pending, breakout is True on the
    bar a base breaks out (and consumes the base)."""
    n = len(h)
    pending_high = np.full(n, np.nan)
    pending_low = np.full(n, np.nan)
    formed_bar = np.full(n, -1)
    breakout = np.zeros(n, dtype=bool)

    # state machine phases:
    # 0 = looking for an anchor swing high
    # 1 = have H1, waiting for pullback low L1
    # 2 = have L1, waiting for second swing high H2
    # 3 = have H2, waiting for pullback low L2
    # 4 = base pending (2 contractions; optionally 3)
    # 5 = have H3, waiting for pullback low L3
    phase = 0
    H1 = L1 = H2 = L2 = H3 = np.nan
    d1 = d2 = np.nan
    a1 = a2 = np.nan
    cur_high = cur_low = np.nan
    formed = -1

    def _reset():
        nonlocal phase, H1, L1, H2, L2, H3, d1, d2, a1, a2
        nonlocal cur_high, cur_low, formed
        phase = 0
        H1 = L1 = H2 = L2 = H3 = np.nan
        d1 = d2 = np.nan
        a1 = a2 = np.nan
        cur_high = cur_low = np.nan
        formed = -1

    def on_swing_high(j: int):
        nonlocal phase, H1, H2, H3, cur_high, cur_low, formed
        hj = h[j]
        if phase == 0:
            if _rising(ema50, j) and hj > ema50[j]:
                H1 = hj
                phase = 1
        elif phase == 1:
            if hj > H1:
                H1 = hj  # anchor extends to a higher high
        elif phase == 2:
            if hj <= H1:
                H2 = hj
                phase = 3
            else:
                H1 = hj  # new high: fresh anchor
                phase = 1
        elif phase == 4:
            if hj <= cur_high:
                H3 = hj  # third-contraction candidate
                phase = 5
            else:
                H1 = hj  # wick above the base high, no close
                phase = 1  # breakout: re-anchor
        elif phase == 5:
            if hj > cur_high:
                H1 = hj
                phase = 1
            elif hj < H3:
                H3 = hj  # tighter third high

    def on_swing_low(j: int):
        nonlocal phase, H1, L1, H2, L2, d1, d2, a1, a2
        nonlocal cur_high, cur_low, formed
        lj = l[j]
        if phase == 1:
            if lj < H1 and lj >= ema_hold * ema50[j]:
                d = (H1 - lj) / H1
                if d >= min_pullback_pct:
                    L1 = lj
                    d1 = d
                    a1 = atr14[j]
                    phase = 2
            elif lj < ema_hold * ema50[j]:
                _reset()  # pullback broke the EMA hold
        elif phase == 2:
            if lj < L1:
                if lj >= ema_hold * ema50[j]:
                    L1 = lj  # pullback deepens; re-measure
                    d1 = (H1 - L1) / H1
                    a1 = atr14[j]
                else:
                    _reset()
        elif phase == 3:
            if lj < H2 and lj >= ema_hold * ema50[j]:
                dd = (H2 - lj) / H2
                if (
                    dd < contraction_ratio * d1
                    and atr14[j] < a1
                ):
                    L2 = lj
                    d2 = dd
                    a2 = atr14[j]
                    cur_high, cur_low, formed = H2, L2, j
                    phase = 4
                else:
                    H1 = H2  # contraction failed: re-anchor
                    phase = 1
            elif lj < ema_hold * ema50[j]:
                _reset()
        elif phase == 5:
            if lj < H3 and lj >= ema_hold * ema50[j]:
                dd = (H3 - lj) / H3
                if dd < contraction_ratio * d2 and atr14[j] < a2:
                    cur_high, cur_low, formed = H3, lj, j
                    phase = 4  # tighter 3-contraction base
                else:
                    phase = 4  # keep the 2-contraction base
            elif lj < ema_hold * ema50[j]:
                _reset()
        elif phase == 4:
            if lj < cur_low:
                _reset()  # base low broken at the swing

    for i in range(n):
        # Confirm the swing at bar j = i - SWING_LAG: all
        # bars it is measured against have closed by i.
        j = i - SWING_LAG
        if 3 <= j <= n - 4:
            if (
                h[j] >= h[j - 3 : j + 4].max()
                and h[j] > h[j - 1]
                and h[j] >= h[j + 1]
            ):
                on_swing_high(j)
            if (
                l[j] <= l[j - 3 : j + 4].min()
                and l[j] < l[j - 1]
                and l[j] <= l[j + 1]
            ):
                on_swing_low(j)

        # A close below the pending base low invalidates it.
        if phase >= 4 and np.isfinite(cur_low) and c[i] < cur_low:
            _reset()

        if phase >= 4:
            pending_high[i] = cur_high
            pending_low[i] = cur_low
            formed_bar[i] = formed
            # Breakout consumes the base.
            if (
                c[i] > cur_high
                and v[i] > vol_mult * vol_ma20[i]
                and _rising(ema50, i)
                and (i - formed) <= max_base_age_bars
            ):
                breakout[i] = True
                _reset()
                # keep this bar's pending_* as recorded above

    return pending_high, pending_low, formed_bar, breakout


def add_signals(
    df: pd.DataFrame,
    contraction_ratio: float = CONTRACTION_RATIO,
    ema_hold: float = EMA_HOLD,
    min_pullback_pct: float = MIN_PULLBACK_PCT,
    max_base_age_bars: int = MAX_BASE_AGE_BARS,
    vol_mult: float = VOL_MULT,
) -> pd.DataFrame:
    df = df.copy()
    h = df["h"].to_numpy(dtype=float)
    l = df["l"].to_numpy(dtype=float)
    c = df["c"].to_numpy(dtype=float)
    v = df["v"].to_numpy(dtype=float)
    ema50 = df["ema50"].to_numpy(dtype=float)
    atr14 = df["atr14"].to_numpy(dtype=float)
    vol_ma20 = df["vol_ma20"].to_numpy(dtype=float)

    ph, pl, _formed, breakout = _detect_bases(
        h, l, c, v, ema50, atr14, vol_ma20,
        contraction_ratio=contraction_ratio,
        ema_hold=ema_hold,
        min_pullback_pct=min_pullback_pct,
        max_base_age_bars=max_base_age_bars,
        vol_mult=vol_mult,
    )
    df["vcp_pending_high"] = ph
    df["vcp_pending_low"] = pl

    long_entry = pd.Series(breakout, index=df.index)
    # Stop level: the base low, frozen at the breakout
    # bar and carried forward until the next breakout.
    stop_level = pd.Series(
        np.where(long_entry, pl, np.nan), index=df.index
    ).ffill()
    df["vcp_stop_level"] = stop_level

    long_exit = (
        crossed_below(df["c"], stop_level)
        & ~long_entry
        & (stop_level == stop_level.shift(1))
    ).fillna(False)

    df["long_entry"] = long_entry.astype(bool)
    df["short_entry"] = pd.Series(False, index=df.index)
    df["long_exit"] = long_exit.astype(bool)
    df["short_exit"] = pd.Series(False, index=df.index)
    return df
