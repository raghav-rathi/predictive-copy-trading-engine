"""Volume Spread Analysis (VSA) indicators.

Tom Williams / Wyckoff VSA: a bar's meaning comes from the
combination of its spread (high - low), its volume, and where
it closes within its range. Four canonical setups, all
defined a priori from the source guides:

    no_demand       -- up bar (c > o), NARROW spread, volume
                       lower than EACH of the prior 2 bars.
                       Effort (volume) is falling while price
                       rises on a thin range: no demand, bearish.
    no_supply       -- mirror image: down bar (c < o), narrow
                       spread, volume lower than each of the
                       prior 2 bars. No supply, bullish.
    stopping_volume -- down bar, WIDE spread, volume ~2x the
                       20-bar average, close in the upper half
                       of the range: sellers pushed hard but
                       buyers absorbed it, bullish.
    upthrust        -- new 20-bar high, close BELOW the bar's
                       midpoint, on above-average volume:
                       a push to new highs that fails, bearish.

Thresholds (fixed a priori, not tuned):
    narrow spread   spread < 0.5 * SMA(spread, 20)
    wide spread     spread > 1.5 * SMA(spread, 20)
    ~2x volume      v > 1.8 * SMA(v, 20)   (stopping volume)
    high volume     v > SMA(v, 20)         (upthrust)
    new high        h > max(h of prior 20 bars)

Columns:

    spread, avg_spread, avg_vol -- spread and its 20-bar SMA,
        volume and its 20-bar SMA
    no_demand, no_supply, stopping_volume, upthrust -- bool setup flags
    bull_setup, bear_setup -- bull = no_supply | stopping_volume;
        bear = no_demand | upthrust
    atr -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses data through bar i
only. The 20-bar averages are NaN until 20 bars.
"""

import pandas as pd

from strategies import base as B

LOOKBACK = 20
NARROW_MULT = 0.5
WIDE_MULT = 1.5
STOP_VOL_MULT = 1.8


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    spread = df["h"] - df["l"]
    df["spread"] = spread
    df["avg_spread"] = B.sma(spread, LOOKBACK)
    df["avg_vol"] = B.sma(df["v"], LOOKBACK)
    mid = (df["h"] + df["l"]) / 2

    up_bar = df["c"] > df["o"]
    down_bar = df["c"] < df["o"]
    narrow = spread < NARROW_MULT * df["avg_spread"]
    wide = spread > WIDE_MULT * df["avg_spread"]
    vol_falling = (df["v"] < df["v"].shift(1)) & (df["v"] < df["v"].shift(2))

    df["no_demand"] = (up_bar & narrow & vol_falling).fillna(False).astype(bool)
    df["no_supply"] = (down_bar & narrow & vol_falling).fillna(False).astype(bool)
    df["stopping_volume"] = (
        down_bar & wide & (df["v"] > STOP_VOL_MULT * df["avg_vol"])
        & (df["c"] > mid)
    ).fillna(False).astype(bool)
    prev_high = df["h"].shift(1).rolling(LOOKBACK, min_periods=LOOKBACK).max()
    df["upthrust"] = (
        (df["h"] > prev_high) & (df["c"] < mid) & (df["v"] > df["avg_vol"])
    ).fillna(False).astype(bool)

    df["bull_setup"] = df["no_supply"] | df["stopping_volume"]
    df["bear_setup"] = df["no_demand"] | df["upthrust"]
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
