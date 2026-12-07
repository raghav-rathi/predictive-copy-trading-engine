"""Weekend-effect indicators.

Calendar-effect family: the weekend session (Friday 20:00
UTC -> Monday 00:00 UTC) is the one stretch of the crypto
week when traditional-market flow is absent and liquidity
thins. This engine trades only that session, in the
direction of Friday's own move -- momentum continuation
into the weekend, not a reversal.

Per-bar columns:

    weekday  -- pandas weekday, Monday=0 .. Sunday=6
    hour     -- UTC hour 0..23
    atr14    -- Wilder ATR(14) (volatility filter + risk)
    day_open -- open of the first bar of the UTC day
                (the 00:00 bar on complete days); the
                reference price for Friday's return
    fri_ret  -- c - day_open: the price move since the
                UTC day's open. Meaningful only on
                Fridays, where it is Friday's return so
                far (00:00 -> this bar's close).

No lookahead: weekday/hour come only from the bar's own
timestamp; day_open uses the current day's 00:00 bar
(open, known since the day started); ATR is Wilder
smoothing through bar i. The signal bar (Friday 19:00)
uses only bars closed by 20:00 UTC.
"""

import pandas as pd

from strategies import base as B

ATR_N = 14


def add_indicators(df: pd.DataFrame, atr_n: int = ATR_N) -> pd.DataFrame:
    df = df.copy()
    ts = pd.to_datetime(df["t"], unit="ms", utc=True)
    df["weekday"] = ts.dt.weekday.to_numpy(int)
    df["hour"] = ts.dt.hour.to_numpy(int)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    day = ts.dt.floor("D")
    df["day_open"] = df["o"].groupby(day.to_numpy()).transform("first")
    df["fri_ret"] = df["c"] - df["day_open"]
    return df
