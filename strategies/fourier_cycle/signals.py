"""Rolling FFT dominant-cycle signals.

Long entry:  the cycle phase is in the rising quadrant
             (-pi/2 < phase < +pi/2) AND the phase is advancing
             (dphase > 0) AND spectral concentration > 0.25 AND
             the close is above EMA(50), on the first bar the
             full condition appears (edge-based, one entry per
             phase turn).
Short entry: the mirror — phase in the descending quadrant
             (|phase| > pi/2) AND dphase < 0 AND concentration
             > 0.25 AND close below EMA(50), first bar only.
Long exit:   the phase stops advancing (dphase <= 0) OR the
             concentration falls below 0.15.
Short exit:  the phase stops retreating (dphase >= 0) OR the
             concentration falls below 0.15.

Entries and exits can never coincide: an entry needs dphase
strictly signed and concentration > 0.25, an exit needs the
opposite sign or concentration < 0.15.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

CONC_ENTRY = 0.25
CONC_EXIT = 0.15


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    phase = df["cycle_phase"].to_numpy(dtype=float)
    dphase = df["dphase"].to_numpy(dtype=float)
    conc = df["spec_conc"].to_numpy(dtype=float)
    c = df["c"].to_numpy(dtype=float)
    ema50 = df["ema_50"].to_numpy(dtype=float)

    rising = (phase > -np.pi / 2) & (phase < np.pi / 2) & (dphase > 0)
    falling = ((phase > np.pi / 2) | (phase < -np.pi / 2)) & (dphase < 0)
    strong = conc > CONC_ENTRY
    above = c > ema50
    below = c < ema50

    long_cond = rising & strong & above
    short_cond = falling & strong & below

    long_prev = np.concatenate([[False], long_cond[:-1]])
    short_prev = np.concatenate([[False], short_cond[:-1]])

    df["long_entry"] = (long_cond & ~long_prev).astype(bool)
    df["short_entry"] = (short_cond & ~short_prev).astype(bool)
    df["long_exit"] = ((dphase <= 0) | (conc < CONC_EXIT)).astype(bool)
    df["short_exit"] = ((dphase >= 0) | (conc < CONC_EXIT)).astype(bool)
    return df
