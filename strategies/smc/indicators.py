"""Smart Money Concepts indicators: swing pivots, structure, BOS/CHoCH, order blocks.

Fixed from the source (MQL5 blog, "Smart Money Concepts (SMC): How
Institutional Price Action Really Works", BY Strategy, 2026-07-05):
BOS breaks the most recent swing high/low in the direction of the
prevailing trend; CHoCH breaks it against the prevailing trend; an
order block is the last opposing candle before a structural break.

Per-bar columns:

    swing_high -- most recent confirmed swing-high level (NaN until
                  the first 5-bar pivot confirms)
    swing_low  -- most recent confirmed swing-low level
    struct     -- prevailing structure: +1 uptrend, -1 downtrend,
                  0 unknown (no break yet)
    bos_bull / bos_bear       -- break of structure with the trend
    choch_bull / choch_bear   -- change of character against the trend
    ob_high / ob_low / ob_dir -- order-block zone of the BOS/CHoCH
                  on that bar (+1 bullish, -1 bearish, 0 none)
    atr14      -- Wilder ATR(14) for risk

No lookahead. Two places where a naive implementation would leak:

1.  Pivots. A swing high at bar k is a 5-bar pivot only once bars
    k+1 and k+2 have closed, so the level is not knowable until bar
    k+2's close. Confirmed pivots are therefore the raw pivot flags
    shifted by 2 bars: at bar i only pivots at index <= i-2 are
    visible, and the state machine only ever tests closes against
    levels confirmed through bar i.
2.  Breaks as crosses, not levels. A BOS/CHoCH fires on the bar
    whose close *crosses* the swing level (close beyond it while
    the prior close was not), matching the house crossed_above /
    crossed_below primitive. A literal level condition (every close
    beyond the level is a BOS) would re-fire a new BOS/CHoCH on
    every bar the market spends beyond the level, spawning a fresh
    order block each time. See CALIBRATION.md.
"""

import numpy as np
import pandas as pd

from strategies import base as B

ATR_N = 14
PIVOT_BARS = 2  # bars each side of a 5-bar pivot
OB_LOOKBACK = 100  # max bars back to find the last opposing candle


def _last_opposing_candle(o, c, i, direction, lookback=OB_LOOKBACK):
    """Last opposing candle strictly before bar i.

    direction +1 (bullish break) -> last down candle (c < o);
    direction -1 (bearish break) -> last up candle (c > o).
    Returns (low, high) of that candle's body, or None if no
    opposing candle is found within ``lookback`` bars.
    """
    lo = max(0, i - lookback)
    for j in range(i - 1, lo - 1, -1):
        if direction == 1 and c[j] < o[j]:
            return (min(o[j], c[j]), max(o[j], c[j]))
        if direction == -1 and c[j] > o[j]:
            return (min(o[j], c[j]), max(o[j], c[j]))
    return None


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    o_v = df["o"].to_numpy(float)
    h_v = df["h"].to_numpy(float)
    l_v = df["l"].to_numpy(float)
    c_v = df["c"].to_numpy(float)

    # 5-bar pivots: swing high at k if h[k] is strictly greater than
    # the highs of the 2 bars each side; swing low mirrored. Edge
    # bars can never be pivots (a comparison against a missing bar
    # is False). A pivot at k is confirmed at bar k+2, so the
    # confirmed series is the pivot flag shifted by 2.
    h_s = df["h"]
    l_s = df["l"]
    piv_high = (
        (h_s > h_s.shift(1))
        & (h_s > h_s.shift(2))
        & (h_s > h_s.shift(-1))
        & (h_s > h_s.shift(-2))
    ).to_numpy(bool)
    piv_low = (
        (l_s < l_s.shift(1))
        & (l_s < l_s.shift(2))
        & (l_s < l_s.shift(-1))
        & (l_s < l_s.shift(-2))
    ).to_numpy(bool)
    conf_high = np.zeros(n, dtype=bool)
    conf_low = np.zeros(n, dtype=bool)
    if n > PIVOT_BARS:
        conf_high[PIVOT_BARS:] = piv_high[:-PIVOT_BARS]
        conf_low[PIVOT_BARS:] = piv_low[:-PIVOT_BARS]

    swing_high = np.full(n, np.nan)
    swing_low = np.full(n, np.nan)
    struct = np.zeros(n, dtype=int)
    bos_bull = np.zeros(n, dtype=bool)
    bos_bear = np.zeros(n, dtype=bool)
    choch_bull = np.zeros(n, dtype=bool)
    choch_bear = np.zeros(n, dtype=bool)
    ob_high = np.full(n, np.nan)
    ob_low = np.full(n, np.nan)
    ob_dir = np.zeros(n, dtype=int)

    last_sh = np.nan
    last_sl = np.nan
    st = 0  # 0 unknown, +1 uptrend, -1 downtrend
    for i in range(n):
        # Newly confirmed pivots become the most recent swing levels.
        # (A pivot confirming at bar i has high < that of bar i
        # itself, so it can never trigger a break on its own bar.)
        if conf_high[i]:
            last_sh = h_v[i - PIVOT_BARS]
        if conf_low[i]:
            last_sl = l_v[i - PIVOT_BARS]
        prev_c = c_v[i - 1] if i > 0 else np.nan

        ev_dir = 0
        if st == 0:
            # No prevailing trend yet: the first close beyond a swing
            # level sets structure silently. It is neither a BOS
            # (needs a prevailing trend to continue) nor a CHoCH
            # (needs one to break against), so it spawns no order
            # block and no entry. See CALIBRATION.md.
            if not np.isnan(last_sh) and c_v[i] > last_sh:
                st = 1
            elif not np.isnan(last_sl) and c_v[i] < last_sl:
                st = -1
        elif st == 1:
            if (
                not np.isnan(last_sh)
                and c_v[i] > last_sh
                and prev_c <= last_sh
            ):
                bos_bull[i] = True
                ev_dir = 1
            elif (
                not np.isnan(last_sl)
                and c_v[i] < last_sl
                and prev_c >= last_sl
            ):
                choch_bear[i] = True
                st = -1
                ev_dir = -1
        else:  # st == -1
            if (
                not np.isnan(last_sl)
                and c_v[i] < last_sl
                and prev_c >= last_sl
            ):
                bos_bear[i] = True
                ev_dir = -1
            elif (
                not np.isnan(last_sh)
                and c_v[i] > last_sh
                and prev_c <= last_sh
            ):
                choch_bull[i] = True
                st = 1
                ev_dir = 1

        if ev_dir != 0:
            ob = _last_opposing_candle(o_v, c_v, i, ev_dir)
            if ob is not None:
                ob_low[i], ob_high[i] = ob
                ob_dir[i] = ev_dir

        swing_high[i] = last_sh
        swing_low[i] = last_sl
        struct[i] = st

    df["swing_high"] = swing_high
    df["swing_low"] = swing_low
    df["struct"] = struct
    df["bos_bull"] = bos_bull
    df["bos_bear"] = bos_bear
    df["choch_bull"] = choch_bull
    df["choch_bear"] = choch_bear
    df["ob_high"] = ob_high
    df["ob_low"] = ob_low
    df["ob_dir"] = ob_dir
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], ATR_N)
    return df
