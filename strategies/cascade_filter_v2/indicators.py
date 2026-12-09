"""Cascade filter v2: directional 3-bar stand-aside + markout measurement.

Batch 57's blanket 6-bar stand-aside was MIXED and strategy-dependent
(day_of_week_effect HELPS +$595.90, hammer HURTS -$478.05, combined
+$117.86). This unit tests the mechanism the 2026-12-06 research
review actually proposed — cascades as a filter for MAKER quoting,
not just entry suppression — in two parts:

(a) ADVERSE SELECTION AVOIDED (``markouts.py``): for every raw
    day_of_week_effect / hammer entry signal, measure the 6-bar
    post-entry markout from the price the harness would have filled
    at (next bar's open). Split the signals into post-cascade
    (a cascade fired on the signal bar or within the 5 bars before
    it — the batch-57 veto window) vs not, and into directionally
    toxic (long after a DOWN cascade / short after an UP cascade)
    vs momentum-aligned (long after an UP cascade / short after a
    DOWN cascade). A negative mean markout on the vetoed set is the
    adverse selection standing aside avoids, in bp/trade.

(b) REFINED RULE (``signals.apply_overlay`` variant ``"dir3"``):
    stand aside only 3 bars (not 6) AND only when the cascade
    bar's close is in the direction AGAINST the entry — a cascade
    against your entry is the toxic case (buying into a forced
    sell-off / selling into a forced squeeze); a cascade WITH your
    entry may be momentum and is left alone. Longs veto on a
    down-cascade within the last 3 signal bars, shorts veto on an
    up-cascade within the last 3 signal bars.

The refined rule is run against the batch-57 blanket 6-bar rule
(variant ``"blanket6"``) and no filter (variant ``"none"``) on both
registry winners, under the maker-with-adverse-selection-haircut
cost model (9bp round trip: 0.015% maker fee + 0.03% haircut per
side — see ``risk.py``), with the taker 11bp model as a
sensitivity. Gate (fixed before running): the refined rule beats
BOTH the blanket rule and no-filter on combined net under the
haircut model.

Cascade definition is unchanged from batch 57
(``strategies.cascade_standaside.indicators``) — range > 3x ATR(14)
AND volume > 2x trailing-20-bar median AND |close-open| > 1.5x
ATR(14); direction = sign(close - open). No re-tuning: the 3-bar
window and the direction condition are the mechanism the review
proposed, written down before the backtest ran (see CALIBRATION.md).

Per-bar columns added by ``indicators.add_indicators``:

    cascade, cascade_dir, stand_aside  -- from cascade_standaside
    stand_aside_dir_long  -- bool, a DOWN cascade fired on this
                             bar or within the previous 2 bars
                             (signal bars); vetoes LONG entries
    stand_aside_dir_short -- bool, an UP cascade fired on this
                             bar or within the previous 2 bars;
                             vetoes SHORT entries

No lookahead: all columns use data through bar i only. Harness
note: a signal on bar i executes at bar i+1's open, so vetoing
signals on the cascade bar and the 2 bars after it suppresses
executions on exactly the 3 bars after the cascade bar.
"""

import pandas as pd

from strategies.cascade_standaside import indicators as casc_ind

STAND_ASIDE_BARS_DIR = 3


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = casc_ind.add_indicators(df)
    down = (df["cascade_dir"] == -1).astype(int)
    up = (df["cascade_dir"] == 1).astype(int)
    df["stand_aside_dir_long"] = (
        down.rolling(STAND_ASIDE_BARS_DIR, min_periods=1).sum() > 0
    ).astype(bool)
    df["stand_aside_dir_short"] = (
        up.rolling(STAND_ASIDE_BARS_DIR, min_periods=1).sum() > 0
    ).astype(bool)
    return df
