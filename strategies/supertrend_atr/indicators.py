"""Supertrend indicators (Olivier Seban).

ATR(10) (Wilder), multiplier 3.0. HL2 = (H + L) / 2.
Basic upper = HL2 + 3 * ATR, basic lower = HL2 - 3 * ATR.
Final bands ratchet with the trend state:

    up-state:   final lower = max(basic lower, prev final lower),
                final upper resets to basic upper (not plotted)
    down-state: final upper = min(basic upper, prev final upper),
                final lower resets to basic lower (not plotted)

State flips on the CLOSE through the active band: close below
the final lower -> down-state (the upper band is plotted); close
above the final upper -> up-state (the lower band is plotted).
The plotted line is the active band: final lower while up,
final upper while down.

Columns:

    atr            -- Wilder ATR(10)
    basic_upper    -- HL2 + 3 * ATR
    basic_lower    -- HL2 - 3 * ATR
    final_upper    -- ratcheted upper band
    final_lower    -- ratcheted lower band
    supertrend     -- the plotted line (active band)
    supertrend_dir -- +1 up-state, -1 down-state, NaN before the
                      first bar with a valid ATR

No lookahead: every value on bar i uses data through bar i only.
The first valid row is bar 9 (ATR(10) needs 10 bars).
"""

import numpy as np
import pandas as pd

from strategies import base as B

ATR_PERIOD = 10
MULTIPLIER = 3.0


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    atr = B.atr(df["h"], df["l"], df["c"], ATR_PERIOD)
    hl2 = (df["h"] + df["l"]) / 2
    basic_up = hl2 + MULTIPLIER * atr
    basic_low = hl2 - MULTIPLIER * atr

    c = df["c"].to_numpy(dtype=float)
    bu = basic_up.to_numpy(dtype=float)
    bl = basic_low.to_numpy(dtype=float)
    n = len(df)

    fup = np.full(n, np.nan)
    flo = np.full(n, np.nan)
    state = np.full(n, np.nan)

    valid = np.where(~np.isnan(bu) & ~np.isnan(bl))[0]
    if len(valid):
        j = int(valid[0])
        fup[j] = bu[j]
        flo[j] = bl[j]
        # Initial state: above the midline -> up, below -> down.
        state[j] = 1.0 if c[j] >= (bu[j] + bl[j]) / 2 else -1.0
        for i in range(j + 1, n):
            if state[i - 1] == 1:
                flo[i] = max(bl[i], flo[i - 1])
                fup[i] = bu[i]
            else:
                fup[i] = min(bu[i], fup[i - 1])
                flo[i] = bl[i]
            # Flip on the close through the active (current-bar)
            # final band.
            if state[i - 1] == 1 and c[i] < flo[i]:
                state[i] = -1.0
            elif state[i - 1] == -1 and c[i] > fup[i]:
                state[i] = 1.0
            else:
                state[i] = state[i - 1]

    line = np.where(state == 1, flo, fup)
    df["atr"] = atr
    df["basic_upper"] = basic_up
    df["basic_lower"] = basic_low
    df["final_upper"] = fup
    df["final_lower"] = flo
    df["supertrend"] = line
    df["supertrend_dir"] = state
    return df
