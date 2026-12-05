"""True Strength Index signals (William Blau).

Long entry:  TSI crosses above its signal AND TSI > 0
             (edge-based, only crosses agreeing with the
             zero-line side).
Short entry: TSI crosses below its signal AND TSI < 0.
Long exit:   TSI crosses below its signal OR TSI crosses
             below 0.
Short exit:  TSI crosses above its signal OR TSI crosses
             above 0.

An entry and its own exit can never coincide on the same bar:
a long entry needs a cross above the signal with TSI > 0,
a long exit needs a cross below the signal or below 0.
All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies import base as B


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    tsi = df["tsi"]
    sig = df["tsi_signal"]

    cross_up = B.crossed_above(tsi, sig)
    cross_dn = B.crossed_below(tsi, sig)
    cross_up_zero = B.crossed_above(tsi, 0)
    cross_dn_zero = B.crossed_below(tsi, 0)

    df["long_entry"] = (cross_up & (tsi > 0)).astype(bool)
    df["short_entry"] = (cross_dn & (tsi < 0)).astype(bool)
    df["long_exit"] = (cross_dn | cross_dn_zero).astype(bool)
    df["short_exit"] = (cross_up | cross_up_zero).astype(bool)
    return df
