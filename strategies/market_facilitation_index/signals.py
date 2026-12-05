"""Bill Williams Market Facilitation Index signals.

Entry (Williams' squat-absorption resolution): the PREVIOUS bar
was a Squat and the current bar resolves it with participation —
long when the current bar closes above the squat bar's high with
volume up vs the squat bar; short on the mirror (close below
the squat bar's low, volume up).

Long exit:  a Fade bar prints OR the close falls below the
            squat bar's low (failed breakout).
Short exit: a Fade bar prints OR the close rises above the
            squat bar's high (failed breakout).

"The squat bar's low/high" for the exit is the most recent
squat bar's low/high (the squat_high / squat_low columns,
forward-filled from the last squat print) — the signal layer
is stateless, so it cannot know which squat triggered the
open position; see CALIBRATION.md for this reading of the spec.

Entries and exits can never coincide on the same bar: an entry
needs volume up vs the squat bar, while a Fade exit needs
volume down; and an entry bar closes above the squat high,
which is above the squat low that would trigger a failed-
breakout exit (mirror for shorts).

All conditions read bar-i data; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import numpy as np
import pandas as pd

# Entry volume must exceed the squat bar's volume by this factor
# (1.0 = any increase, per spec).
VOL_MULT = 1.0
# Include the failed-breakout exit alongside the Fade exit.
USE_FAIL_EXIT = True


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"].to_numpy(dtype=float)
    h = df["h"].to_numpy(dtype=float)
    l = df["l"].to_numpy(dtype=float)
    v = df["v"].to_numpy(dtype=float)
    is_squat = df["is_squat"].to_numpy(dtype=bool)
    is_fade = df["is_fade"].to_numpy(dtype=bool)
    squat_high = df["squat_high"].to_numpy(dtype=float)
    squat_low = df["squat_low"].to_numpy(dtype=float)

    squat_prev = np.concatenate([[False], is_squat[:-1]])
    h_prev = np.concatenate([[np.nan], h[:-1]])
    l_prev = np.concatenate([[np.nan], l[:-1]])
    v_prev = np.concatenate([[np.nan], v[:-1]])

    df["long_entry"] = (
        squat_prev & (c > h_prev) & (v > VOL_MULT * v_prev)
    ).astype(bool)
    df["short_entry"] = (
        squat_prev & (c < l_prev) & (v > VOL_MULT * v_prev)
    ).astype(bool)
    if USE_FAIL_EXIT:
        df["long_exit"] = (is_fade | (c < squat_low)).astype(bool)
        df["short_exit"] = (is_fade | (c > squat_high)).astype(bool)
    else:
        df["long_exit"] = is_fade.astype(bool)
        df["short_exit"] = is_fade.astype(bool)
    return df
