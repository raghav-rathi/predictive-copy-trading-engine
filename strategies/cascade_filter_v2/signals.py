"""Cascade filter v2 signals: three entry-filter variants.

Variants (``apply_overlay(df, variant)``):

    "none"      -- no veto; the raw underlying entries.
    "blanket6"  -- batch-57 rule: suppress ALL new entries while
                   ``stand_aside`` is True (cascade bar + 5 bars
                   after, either direction).
    "dir3"      -- refined rule: suppress a LONG entry only while
                   ``stand_aside_dir_long`` is True (a DOWN
                   cascade within the last 3 signal bars) and a
                   SHORT entry only while ``stand_aside_dir_short``
                   is True (an UP cascade within the last 3
                   signal bars). A cascade in the entry's own
                   direction does not veto.

Exits are unchanged in every variant: the filter can only veto an
entry, never exit a position or flip a side.

``add_signals(df, underlying=..., variant=...)`` builds the full
stack for one underlying (its own indicators, the cascade
indicators, its own signals, then the overlay). Supported
underlyings are the ledger's two registry winners,
``day_of_week_effect`` and ``hammer``.

Signal columns are boolean, no NaN, no lookahead.
"""

import pandas as pd

from strategies.cascade_filter_v2 import indicators as filt_ind
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig

UNDERLYINGS = ("day_of_week_effect", "hammer")
VARIANTS = ("none", "blanket6", "dir3")


def apply_overlay(df: pd.DataFrame, variant: str = "dir3") -> pd.DataFrame:
    """AND the entry columns with the variant's veto; exits unchanged."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; expected one of {VARIANTS}")
    df = df.copy()
    if variant == "none":
        df["long_entry"] = df["long_entry"].fillna(False).astype(bool)
        df["short_entry"] = df["short_entry"].fillna(False).astype(bool)
    elif variant == "blanket6":
        if "stand_aside" not in df.columns:
            raise ValueError("apply_overlay 'blanket6' requires a 'stand_aside' column — run cascade_filter_v2.indicators.add_indicators first")
        blocked = df["stand_aside"].fillna(False).to_numpy(bool)
        df["long_entry"] = (df["long_entry"].fillna(False).to_numpy(bool) & ~blocked).astype(bool)
        df["short_entry"] = (df["short_entry"].fillna(False).to_numpy(bool) & ~blocked).astype(bool)
    else:  # "dir3"
        if "stand_aside_dir_long" not in df.columns or "stand_aside_dir_short" not in df.columns:
            raise ValueError("apply_overlay 'dir3' requires 'stand_aside_dir_long'/'stand_aside_dir_short' columns — run cascade_filter_v2.indicators.add_indicators first")
        blocked_long = df["stand_aside_dir_long"].fillna(False).to_numpy(bool)
        blocked_short = df["stand_aside_dir_short"].fillna(False).to_numpy(bool)
        df["long_entry"] = (df["long_entry"].fillna(False).to_numpy(bool) & ~blocked_long).astype(bool)
        df["short_entry"] = (df["short_entry"].fillna(False).to_numpy(bool) & ~blocked_short).astype(bool)
    df["long_exit"] = df["long_exit"].fillna(False).astype(bool)
    df["short_exit"] = df["short_exit"].fillna(False).astype(bool)
    return df


def add_signals(
    df: pd.DataFrame,
    underlying: str = "day_of_week_effect",
    variant: str = "dir3",
) -> pd.DataFrame:
    if underlying == "day_of_week_effect":
        df = dowe_ind.add_indicators(df)
    elif underlying == "hammer":
        df = hammer_ind.add_indicators(df)
    else:
        raise ValueError(f"unknown underlying {underlying!r}; expected one of {UNDERLYINGS}")
    df = filt_ind.add_indicators(df)
    if underlying == "day_of_week_effect":
        df = dowe_sig.add_signals(df)
    else:
        df = hammer_sig.add_signals(df)
    return apply_overlay(df, variant=variant)
