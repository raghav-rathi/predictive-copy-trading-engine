"""Maker-pullback setup signals.

A setup is a pullback that touches the session VWAP while the
trend filter holds — and the bar must close back on the trend
side of VWAP, so the limit order posted at VWAP sits passively
below the market (long) / above the market (short) instead of
crossing it:

    long_setup  = close > EMA(50) AND close > VWAP
                  AND low <= VWAP
                  (the bar wicked down to VWAP and closed back
                  above it, trend intact)
    short_setup = close < EMA(50) AND close < VWAP
                  AND high >= VWAP
                  (the bar wicked up to VWAP and closed back
                  below it, trend intact)

The setup on bar i posts a limit order at VWAP (price vwap_day[i])
effective from bar i+1; the fill and exit logic lives in
``engine.run_engine``. A setup never exits a position — exits are
the engine's target/stop/max-hold only.

The close-side condition is part of the fixed rule, not a tuned
filter: a buy limit above the current price (close < VWAP) would
be marketable, not a maker order, and this strategy is maker-first
by design (see CALIBRATION.md).

Signal columns are boolean, no NaN, no lookahead: the setup on
bar i uses only bar i's close, EMA, ATR and VWAP.
"""

import pandas as pd


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["c"]
    ema = df["ema50"]
    vwap = df["vwap_day"]
    long_setup = (
        (c > ema) & (c > vwap) & (df["l"] <= vwap)
    ).fillna(False)
    short_setup = (
        (c < ema) & (c < vwap) & (df["h"] >= vwap)
    ).fillna(False)
    df["long_setup"] = long_setup.astype(bool)
    df["short_setup"] = short_setup.astype(bool)
    return df
