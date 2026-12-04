"""Delta-neutral funding farm signals.

State machine over the hourly bars (one coin held at a time):

- Flat + top-ranked coin's 7d avg funding > 0  -> OPEN the farm on
  that coin (long_entry=True).
- Holding H + H's 7d avg funding < 0          -> CLOSE to flat
  (long_exit=True).
- Holding H + another coin's 7d avg beats H's by more than the
  switch cost over the 720h horizon, i.e.
  (candidate 7d avg - held 7d avg) x 720h x $10,000 > $22.00
  (equivalently a > 2.68 APY-point gap)        -> SWITCH: close H
  and open the candidate (long_exit=True AND long_entry=True on
  the same bar).
- Otherwise hold.

COLUMN ENCODING (deviation documented): this strategy is
market-neutral, not directional, so the standard signal columns
encode farm state rather than a directional position:

    long_entry  -- open the farm (or open the new leg of a switch)
    short_entry -- always False (unused)
    long_exit   -- close the farm to flat (or close the old leg of
                   a switch)
    short_exit  -- always False (unused)
    farm_coin   -- coin held AFTER this bar's signal (None if flat)
    farm_action -- "open" / "close" / "switch" / "hold" / "flat"

The custom runner (run_backtest.py) reads farm_coin/farm_action
directly; the long_entry/long_exit columns exist so the strategy
registers and reads like every other strategy. All conditions
read bar-i funding (7d averages through bar i); the runner
applies the decision at the end of bar i, so funding for hour i
accrues to the coin held entering bar i. No lookahead.
"""

import numpy as np
import pandas as pd

from strategies.delta_neutral_funding_farm import risk as R
from strategies.delta_neutral_funding_farm.indicators import COINS


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    le = np.zeros(n, dtype=bool)
    se = np.zeros(n, dtype=bool)
    lx = np.zeros(n, dtype=bool)
    sx = np.zeros(n, dtype=bool)
    farm_coin: list = [None] * n
    farm_action: list = ["flat"] * n

    top = df["funding_rank"].to_numpy()
    top_rate = df["fund_7d_top"].to_numpy(dtype=float)
    rates = {c: df[f"fund_7d_{c}"].to_numpy(dtype=float) for c in COINS}

    held = None
    for i in range(n):
        if np.isnan(top_rate[i]):
            # 7d average not yet valid (should not happen after
            # warmup given pre-window funding history).
            farm_coin[i] = held
            farm_action[i] = "hold" if held is not None else "flat"
            continue
        if held is None:
            if top_rate[i] > 0:
                le[i] = True
                held = str(top[i])
                farm_action[i] = "open"
            else:
                farm_action[i] = "flat"
        else:
            held_rate = rates[held][i]
            if held_rate < 0:
                lx[i] = True
                held = None
                farm_action[i] = "close"
            elif str(top[i]) != held:
                gain_usd = (top_rate[i] - held_rate) * R.HORIZON_HOURS * R.NOTIONAL
                if gain_usd > R.SWITCH_COST_USD:
                    lx[i] = True
                    le[i] = True
                    held = str(top[i])
                    farm_action[i] = "switch"
                else:
                    farm_action[i] = "hold"
            else:
                farm_action[i] = "hold"
        farm_coin[i] = held

    df["long_entry"] = le
    df["short_entry"] = se
    df["long_exit"] = lx
    df["short_exit"] = sx
    df["farm_coin"] = farm_coin
    df["farm_action"] = farm_action
    return df
