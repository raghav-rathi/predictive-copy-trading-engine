"""ARIMA(5,1,0) forecast-direction signals.

Long entry:  1-step forecast of the next log return > +0.0005
             AND close above EMA(50).
Short entry: forecast < -0.0005 AND close below EMA(50).
Long exit:   forecast changes sign (forecast < 0) OR close
             drops below EMA(50).
Short exit:  forecast changes sign (forecast > 0) OR close
             rises above EMA(50).

Entries are level-based (the condition is re-checked every
bar; the harness holds one position at a time, so a standing
condition does not stack entries). The +/-0.0005 dead-band
keeps the near-zero forecasts -- which is where an ARIMA
forecast spends most of its life -- from trading noise.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.arima_forecast.indicators import FC_LONG, FC_SHORT


def add_signals(df: pd.DataFrame, fc_long: float = FC_LONG,
                fc_short: float = FC_SHORT) -> pd.DataFrame:
    df = df.copy()
    fc = df["arima_fc"]
    c = df["c"]
    ema50 = df["ema_50"]

    df["long_entry"] = ((fc > fc_long) & (c > ema50)).fillna(False).astype(bool)
    df["short_entry"] = ((fc < fc_short) & (c < ema50)).fillna(False).astype(bool)
    df["long_exit"] = ((fc < 0) | (c < ema50)).fillna(False).astype(bool)
    df["short_exit"] = ((fc > 0) | (c > ema50)).fillna(False).astype(bool)
    return df
