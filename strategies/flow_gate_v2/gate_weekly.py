"""Apply the WEEKLY wallet-flow gate to day_of_week_effect / hammer.

The gate rule is identical to batch 59's daily gate
(``strategies.wallet_flow_gate.gate.apply_flow_gate``) — this
module only swaps the z series: the weekly flow z from
``flow_weekly.weekly_flow_z`` instead of the daily one.

Gate rule (fixed a priori, threshold 0, never tuned):

* LONG entries pass only when the coin's weekly flow z > 0.
* SHORT entries pass only when the coin's weekly flow z < 0.
* Entries are vetoed otherwise — including z == 0 and z NaN
  (no flow history yet: the first 31 days of the window).
* Exits are NEVER gated: a position already open keeps its risk
  exits (hard stop / trail / max hold / signal exit) exactly as
  the base strategy defines them. Only new entries are vetoed.

The z value attached to a bar is ``z`` for that bar's UTC date,
which is built from the LAST COMPLETED week's flow (see
``flow_weekly.weekly_flow_z``), so it is known at any hour of
the signal day — no lookahead, including for hammer signals
that fire mid-day. The harness executes a signal from bar i-1
at bar i's open, i.e. after the signal bar has closed; the gate
is evaluated on the signal bar, so the flow information it uses
was available before execution.
"""

from __future__ import annotations

import pandas as pd

from strategies.wallet_flow_gate.gate import apply_flow_gate

Z_THRESHOLD = 0.0  # fixed a priori; long needs z > 0, short needs z < 0


def apply_weekly_flow_gate(df: pd.DataFrame, z_weekly: pd.DataFrame,
                           coin: str) -> tuple[pd.DataFrame, dict]:
    """Veto entries against the weekly flow z for each bar's UTC date.

    ``df`` must already carry boolean ``long_entry`` /
    ``short_entry`` columns (from the source strategy's
    ``add_signals``) and a ``t`` column of bar-open timestamps in
    ms. ``z_weekly`` is the per-day weekly-z frame from
    :func:`flow_weekly.weekly_flow_z` (tz-aware UTC-midnight
    index). Returns (gated df, stats dict). The input frame is
    not modified. Delegates to batch 59's gate — the rule is
    unchanged; only the z series is weekly.
    """
    gated, stats = apply_flow_gate(df, z_weekly, coin)
    stats["gate"] = "weekly_flow_z"
    stats["z_threshold"] = Z_THRESHOLD
    return gated, stats
