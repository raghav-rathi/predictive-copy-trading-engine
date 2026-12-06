"""Stand-aside overlay signals.

The overlay takes an underlying strategy's entry/exit columns and
suppresses NEW entries while ``stand_aside`` is True (the 6 bars
after a cascade bar, either direction, either coin). Existing
positions are untouched: their exits — hard stop, chandelier trail,
max hold, and the underlying's own signal exits — run unchanged.
The overlay never exits a position and never flips a side; it can
only veto an entry.

    long_entry  = underlying long_entry  AND NOT stand_aside
    short_entry = underlying short_entry AND NOT stand_aside
    long_exit   = underlying long_exit   (unchanged)
    short_exit  = underlying short_exit  (unchanged)

``add_signals(df, underlying=...)`` builds the full stack for one
underlying: its own indicators, the cascade indicators, its own
signals, then the overlay. Supported underlyings are the ledger's
two registry winners, ``day_of_week_effect`` and ``hammer``.

Signal columns are boolean, no NaN, no lookahead: stand_aside on
bar i depends only on cascades on bars i-5 .. i.
"""

import pandas as pd

from strategies.cascade_standaside import indicators as casc_ind
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig

UNDERLYINGS = ("day_of_week_effect", "hammer")


def apply_overlay(df: pd.DataFrame) -> pd.DataFrame:
    """AND the entry columns with NOT(stand_aside); exits unchanged."""
    df = df.copy()
    if "stand_aside" not in df.columns:
        raise ValueError("apply_overlay requires a 'stand_aside' column — run cascade_standaside.indicators.add_indicators first")
    blocked = df["stand_aside"].fillna(False).to_numpy(bool)
    df["long_entry"] = (df["long_entry"].fillna(False).to_numpy(bool) & ~blocked).astype(bool)
    df["short_entry"] = (df["short_entry"].fillna(False).to_numpy(bool) & ~blocked).astype(bool)
    df["long_exit"] = df["long_exit"].fillna(False).astype(bool)
    df["short_exit"] = df["short_exit"].fillna(False).astype(bool)
    return df


def add_signals(df: pd.DataFrame, underlying: str = "day_of_week_effect") -> pd.DataFrame:
    if underlying == "day_of_week_effect":
        df = dowe_ind.add_indicators(df)
    elif underlying == "hammer":
        df = hammer_ind.add_indicators(df)
    else:
        raise ValueError(f"unknown underlying {underlying!r}; expected one of {UNDERLYINGS}")
    df = casc_ind.add_indicators(df)
    if underlying == "day_of_week_effect":
        df = dowe_sig.add_signals(df)
    else:
        df = hammer_sig.add_signals(df)
    return apply_overlay(df)
