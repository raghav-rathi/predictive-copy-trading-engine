"""Apply the wallet-flow gate to day_of_week_effect / hammer signals.

Gate rule (fixed a priori, threshold 0, never tuned):

* LONG entries pass only when the coin's flow z > 0.
* SHORT entries pass only when the coin's flow z < 0.
* Entries are vetoed otherwise — including z == 0 and z NaN
  (no flow history yet: the first 31 days of the window).
* Exits are NEVER gated: a position already open keeps its risk
  exits (hard stop / trail / max hold / signal exit) exactly as the
  base strategy defines them. Only new entries are vetoed.

The z value attached to a bar is ``z`` for that bar's UTC date,
which is built from the LAST COMPLETED day's flow (see
``flow.flow_z``), so it is known at any hour of the signal day —
no lookahead, including for hammer signals that fire mid-day.
The harness executes a signal from bar i-1 at bar i's open, i.e.
after the signal bar has closed; the gate is evaluated on the
signal bar, so the flow information it uses was available before
execution.

Signal functions are imported from the source strategies
(``strategies.day_of_week_effect.signals`` and
``strategies.hammer.signals``) — this module only vetoes entries,
it never reimplements their logic.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

Z_THRESHOLD = 0.0  # fixed a priori; long needs z > 0, short needs z < 0


def apply_flow_gate(df: pd.DataFrame, z: pd.DataFrame,
                    coin: str) -> tuple[pd.DataFrame, dict]:
    """Veto entries against the flow z for each bar's UTC date.

    ``df`` must already carry boolean ``long_entry`` / ``short_entry``
    columns (from the source strategy's ``add_signals``) and a ``t``
    column of bar-open timestamps in ms. ``z`` is the per-day z-score
    frame from :func:`flow.flow_z` (tz-aware UTC-midnight index).
    Returns (gated df, stats dict). The input frame is not modified.
    """
    out = df.copy()
    if coin not in z.columns:
        raise ValueError(f"no flow z column for coin {coin!r}")
    bar_days = pd.to_datetime(out["t"], unit="ms", utc=True).dt.floor("D")
    z_lookup = z[coin]
    # .map against the z Series: days outside the z index (none in
    # practice — the z frame spans the whole window) map to NaN.
    flow_z = bar_days.map(z_lookup)
    flow_z = pd.Series(np.asarray(flow_z, dtype=float), index=out.index)
    out["flow_z"] = flow_z

    long_ok = (flow_z > Z_THRESHOLD).fillna(False).to_numpy(dtype=bool)
    short_ok = (flow_z < -Z_THRESHOLD).fillna(False).to_numpy(dtype=bool)

    orig_long = out["long_entry"].fillna(False).to_numpy(dtype=bool)
    orig_short = out["short_entry"].fillna(False).to_numpy(dtype=bool)
    new_long = orig_long & long_ok
    new_short = orig_short & short_ok

    stats = {
        "coin": coin,
        "bars": int(len(out)),
        "long_signals": int(orig_long.sum()),
        "short_signals": int(orig_short.sum()),
        "long_vetoed": int((orig_long & ~new_long).sum()),
        "short_vetoed": int((orig_short & ~new_short).sum()),
        "long_kept": int(new_long.sum()),
        "short_kept": int(new_short.sum()),
        "nan_z_bars": int(flow_z.isna().sum()),
    }
    out["long_entry"] = new_long
    out["short_entry"] = new_short
    return out, stats
