"""Walk-forward hour-of-day seasonality indicators.

QuantPedia's Bitcoin seasonality note finds hourly returns are
not uniform across the UTC day (22:00/23:00 UTC strongest,
03:00/04:00 weakest); Hansen et al. (2021) find the same kind
of hour-of-day periodicity in crypto volatility and liquidity.
This strategy does NOT hard-code those hours -- it learns them
from trailing data:

    hour      = (t // 3_600_000) % 24          (UTC hour of bar i)
    hour_next = ((t + 3_600_000) // 3_600_000) % 24
    r         = ln(c / c.shift(1))             (log return of bar i)
    hour_mean_h = trailing 720-bar (30-day) mean of r over bars
                  whose hour == h, per h in 0..23.

Each hour_mean_h is a rolling mean over a masked return column
(r where hour == h, else NaN). The rank of the 24 hours is
recomputed every bar (rank 1 = highest trailing mean return);
ties are broken by hour order (method="first"), so the top-6
and bottom-6 sets always have exactly 6 members once all 24
means are valid.

Per-bar columns:

    hour, hour_next
    hour_mean_0 .. hour_mean_23
    hour_rank  -- rank of the CURRENT bar's hour (1..24)
    hour_mean  -- trailing mean return of the current bar's hour

SPEC CORRECTION (see CALIBRATION.md): the brief specifies
rolling(720, min_periods=240) on the masked columns. That can
never produce a value: each hour occurs once per 24 bars, so
any 720-bar window holds at most 30 non-NaN values for a given
hour -- min_periods=240 is unreachable and every hour_mean
would be NaN forever (zero trades). The shipped value is
min_periods=10, i.e. at least 10 of the 30 possible
observations of that hour in the window (10 days of that
hour). First values appear at bar ~216; WARMUP=780 covers it.

No lookahead: every mean at bar i uses only returns through
bar i, and hour_next is known from bar i's own timestamp.
"""

import numpy as np
import pandas as pd

LOOKBACK = 720
MIN_PERIODS = 10
N_HOURS = 24
RANK_METHOD = "first"


def _rank_matrix(df: pd.DataFrame) -> np.ndarray:
    """(n, 24) ranks of hour_mean_0..23; rank 1 = highest mean.

    NaN means rank NaN (not in any top/bottom set). Ties are
    broken by hour order so top-6 / bottom-6 are exact sets.
    """
    cols = [f"hour_mean_{h}" for h in range(N_HOURS)]
    ranks = df[cols].rank(axis=1, ascending=False, method=RANK_METHOD)
    return ranks.to_numpy(dtype=float)


def add_indicators(
    df: pd.DataFrame,
    lookback: int = LOOKBACK,
    min_periods: int = MIN_PERIODS,
) -> pd.DataFrame:
    df = df.copy()
    t = df["t"].to_numpy(dtype=np.int64)
    hour = (t // 3_600_000) % 24
    df["hour"] = hour
    df["hour_next"] = ((t + 3_600_000) // 3_600_000) % 24
    r = np.log(df["c"] / df["c"].shift(1))
    hour_arr = pd.Series(hour, index=df.index)
    for h in range(N_HOURS):
        masked = r.where(hour_arr == h)
        df[f"hour_mean_{h}"] = masked.rolling(
            lookback, min_periods=min_periods
        ).mean()
    ranks = _rank_matrix(df)
    idx = np.arange(len(df))
    df["hour_rank"] = ranks[idx, hour]
    means = df[[f"hour_mean_{h}" for h in range(N_HOURS)]].to_numpy(dtype=float)
    df["hour_mean"] = means[idx, hour]
    return df
