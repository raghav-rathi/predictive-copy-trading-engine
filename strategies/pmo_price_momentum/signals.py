"""Price Momentum Oscillator signals (Carl Swenlin).

Long entry:  PMO crosses above its signal line (edge-based).
Short entry: PMO crosses below its signal line.
Long exit:   PMO crosses below its signal line (same bar as
             a short entry).
Short exit:  PMO crosses above its signal line (same bar as
             a long entry).

An entry and its own exit can never coincide on the same bar:
a long entry needs a cross above, a long exit needs a cross
below. All conditions read bar-i closes; the harness executes
at bar i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies import base as B


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    pmo = df["pmo"]
    sig = df["pmo_signal"]

    cross_up = B.crossed_above(pmo, sig)
    cross_dn = B.crossed_below(pmo, sig)

    df["long_entry"] = cross_up.astype(bool)
    df["short_entry"] = cross_dn.astype(bool)
    df["long_exit"] = cross_dn.astype(bool)
    df["short_exit"] = cross_up.astype(bool)
    return df
