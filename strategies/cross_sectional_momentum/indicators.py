"""Cross-sectional momentum indicators (Jegadeesh & Titman 1993).

3-asset cross-sectional momentum rotation on BTC / ETH / HYPE.
Formation: trailing ``formation``-bar return SKIPPING the most
recent ``skip`` bars (the J-T "skip a period" adapted to hourly
bars), computed from log closes:

    mom[i] = c[i-skip] / c[i-skip-formation] - 1
           = exp(log c[i-skip] - log c[i-skip-formation]) - 1

With the shipped defaults (formation=72, skip=24) the return
covers bars i-96..i-24 -- a 3-day formation window ending one
day ago. A jump inside the skipped 24 bars therefore cannot
change mom[i].

Ranks are computed cross-sectionally each bar: rank 1 = highest
mom, rank 3 = lowest. Ranks are aligned on the bar timestamp
``t`` (the coins do not all start on the same bar -- HYPE's
cache starts 2 bars after BTC/ETH -- so ranking by row position
would misalign timestamps). Ties are broken deterministically
by coin order (BTC, ETH, HYPE) via pandas rank(method="first").

Per-coin columns added:

    mom72     -- skipped formation return (NaN until bar
                 skip+formation)
    mom_rank  -- 1..3 cross-sectional rank (NaN while mom is NaN)
    atr14     -- Wilder ATR(14) for risk

This is a MULTI-COIN strategy: the entry point is
``add_indicators_multi(frames)`` taking a dict of coin ->
DataFrame. No lookahead: mom[i] uses closes at i-24 and
i-96 only, and ranks at bar i use only mom values at bar i.
"""

import numpy as np
import pandas as pd

from strategies import base as B

FORMATION = 72
SKIP = 24
ATR_N = 14
COINS = ["BTC", "ETH", "HYPE"]


def _momentum(close: pd.Series, formation: int = FORMATION,
              skip: int = SKIP) -> pd.Series:
    logc = np.log(close.astype(float))
    return np.expm1(logc.shift(skip) - logc.shift(skip + formation))


def add_indicators_multi(
    frames: dict[str, pd.DataFrame],
    formation: int = FORMATION,
    skip: int = SKIP,
    atr_n: int = ATR_N,
) -> dict[str, pd.DataFrame]:
    """Add mom72 / mom_rank / atr14 to each coin's frame.

    ``frames`` maps coin -> OHLCV DataFrame (contract in
    strategies/base.py). Returns a new dict of copies; the
    input frames are not mutated. Ranks are computed on the
    union of timestamps so coins are always compared on the
    same bar.
    """
    out: dict[str, pd.DataFrame] = {}
    mom_by_t: dict[str, pd.Series] = {}
    for coin, df in frames.items():
        d = df.copy()
        mom = _momentum(d["c"], formation=formation, skip=skip)
        d["mom72"] = mom
        d["atr14"] = B.atr(d["h"], d["l"], d["c"], atr_n)
        out[coin] = d
        mom_by_t[coin] = pd.Series(mom.to_numpy(), index=d["t"].to_numpy())

    # Cross-sectional rank per timestamp (1 = highest mom).
    mom_df = pd.DataFrame(mom_by_t)
    ranks = mom_df.rank(axis=1, ascending=False, method="first")
    for coin, d in out.items():
        d["mom_rank"] = ranks[coin].reindex(d["t"].to_numpy()).to_numpy()
    return out


# Single-coin alias kept only so the module mirrors the house
# layout; the SPEC contract for this slug is the multi-coin
# function (see __init__.py). Calling it on one coin ranks it
# against itself (always rank 1 once mom is valid).
def add_indicators(
    df: pd.DataFrame, formation: int = FORMATION, skip: int = SKIP,
    atr_n: int = ATR_N,
) -> pd.DataFrame:
    return add_indicators_multi({"BTC": df}, formation=formation,
                                skip=skip, atr_n=atr_n)["BTC"]
