"""Z-score mean-reversion signals (plain level-based rules).

Long entry:  z < -2.0 (price stretched 2 sigma below its 20-bar mean).
Short entry: z > +2.0 (price stretched 2 sigma above its 20-bar mean).
Long exit:   z >= 0 (price back to the mean).
Short exit:  z <= 0 (price back to the mean).

Level-based, not edge-based: every bar with z beyond +/-2 is an
entry signal (the harness takes the first, since it holds one
position at a time), and every bar at/past 0 is an exit signal.
No extra filter.

This differs from strategies/zscore_reversion, which enters on the
CROSS of z through +/-2 and exits on the CROSS of z through 0, and
from strategies/mean_reversion_zscore, which enters only on the
cross BACK through +/-2 and only when the SMA(50) slope agrees.
Here a persistent stretch keeps signalling entry and the exit is
any bar at/past the mean.

Signal columns are boolean, no NaN, no lookahead (the harness
executes at the next bar's open).
"""

import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    z = df["zscore"]
    df["long_entry"] = (z < -2.0).fillna(False).astype(bool)
    df["short_entry"] = (z > 2.0).fillna(False).astype(bool)
    df["long_exit"] = (z >= 0).fillna(False).astype(bool)
    df["short_exit"] = (z <= 0).fillna(False).astype(bool)
    return df
