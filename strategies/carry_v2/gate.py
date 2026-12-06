"""Carry v2 gate: persistence-gated funding carry (batch 57, ledger exp. #1).

A coin is enterable only when its trailing-24h mean funding rate is
sustained above GATE_RATE = 0.0025%/hr (2.5e-05). That is 2x the
baseline interest component of Hyperliquid funding (0.00125%/hr,
~10.95% APR; see README.md), so the gate admits only coins whose
funding is running at least twice the structural baseline.

SIGN CONVENTION (same as delta_neutral_funding_farm, verified
against strategies/funding_fade and strategies/backtest.py
funding_pnl_usd): funding_rate > 0 means LONGS pay SHORTS, so a
SHORT perp EARNS +rate per hour. The carry holds short perp +
long spot, so its hourly funding PnL is +notional x funding_rate
of the held coin.

Predicted-funding agreement (LIVE-ONLY): the live Hyperliquid
info endpoint type "predictedFunding" returns the funding rate
predicted for the next funding interval. There is NO historical
predicted-funding series, so the backtest validates persistence +
rotation + maker costs WITHOUT the predicted leg. In live paper
trading, check_predicted_agreement() must ALSO pass before an
entry (predicted rate > 0, same sign as the realised rate).
That leg is unit-tested on mocked responses here and is never
called by the backtest or the tests against the live endpoint.
"""

import json
import os
import urllib.request

import numpy as np
import pandas as pd

COINS = ("BTC", "ETH", "HYPE")

# Gate: trailing-24h mean funding rate must exceed 0.0025%/hr.
GATE_RATE = 0.000025
GATE_WINDOW_HOURS = 24
AVG_HOURS = 168  # 7-day rolling mean, the ranking / rotation metric

HYPERLIQUID_INFO_URL = "https://api.hyperliquid.xyz/info"

_CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "funding")


def _load_funding_csv(coin: str) -> pd.DataFrame:
    path = os.path.join(_CACHE_DIR, f"{coin}_1h.csv")
    if not os.path.exists(path):
        raise ValueError(
            f"carry_v2: no funding cache for coin {coin!r} at {path}. "
            "Run `python3 strategies/funding_fade/fetch_funding.py "
            f"{coin}` to populate data/funding/ (local cache)."
        )
    return pd.read_csv(path)


def add_indicators(
    df: pd.DataFrame,
    funding_dfs: dict[str, pd.DataFrame] | None = None,
) -> pd.DataFrame:
    """Merge funding onto the hourly grid; add 24h/7d means and gates.

    Columns added per coin: fund_<COIN> (hourly rate),
    fund_24h_<COIN> (trailing-24h mean), fund_7d_<COIN> (168h mean),
    gate_<COIN> (fund_24h > GATE_RATE). Plus fund_7d_top, funding_rank
    (highest 7d avg) and gate_top (gated coin with the highest 7d avg,
    or None when no coin passes the gate).

    Causality: rolling means are computed on the FULL funding history
    (cache starts ~220h before the backtest window) BEFORE merging,
    so each bar's means use only funding rows with t <= the bar's t.
    No lookahead. Missing funding rows raise, never fill with zeros.
    """
    df = df.copy()
    for coin in COINS:
        if funding_dfs is not None:
            f = funding_dfs[coin][["t", "funding_rate"]].copy()
        else:
            f = _load_funding_csv(coin)
        f["t"] = f["t"].astype("int64")
        f = f.drop_duplicates(subset="t", keep="first").sort_values("t")
        f[f"fund_24h_{coin}"] = f["funding_rate"].rolling(
            GATE_WINDOW_HOURS, min_periods=GATE_WINDOW_HOURS
        ).mean()
        f[f"fund_7d_{coin}"] = f["funding_rate"].rolling(
            AVG_HOURS, min_periods=AVG_HOURS
        ).mean()
        f = f.rename(columns={"funding_rate": f"fund_{coin}"})
        df = df.merge(
            f[["t", f"fund_{coin}", f"fund_24h_{coin}", f"fund_7d_{coin}"]],
            on="t",
            how="left",
        )
    raw_cols = [f"fund_{c}" for c in COINS]
    missing = df[raw_cols].isna()
    if missing.any().any():
        bad = missing.any(axis=1)
        first = df.loc[bad, "t"].iloc[0]
        n_missing = int(bad.sum())
        raise ValueError(
            "carry_v2: "
            f"{n_missing} bars have no funding row (first missing t={first}). "
            "Re-run fetch_funding.py to refresh data/funding/; "
            "never fill missing funding with zeros."
        )
    avg_cols = [f"fund_7d_{c}" for c in COINS]
    df["fund_7d_top"] = df[avg_cols].max(axis=1)
    vals = df[avg_cols].to_numpy(dtype=float)
    rank_idx = np.argmax(np.where(np.isnan(vals), -np.inf, vals), axis=1)
    df["funding_rank"] = [COINS[i] for i in rank_idx]
    for coin in COINS:
        df[f"gate_{coin}"] = df[f"fund_24h_{coin}"] > GATE_RATE
    # gate_top: among gated coins, the one with the highest 7d avg.
    gate_top: list = [None] * len(df)
    gated = df[[f"gate_{c}" for c in COINS]].to_numpy(dtype=bool)
    for i in range(len(df)):
        cand = [c for j, c in enumerate(COINS) if gated[i, j]]
        if not cand:
            continue
        best = max(cand, key=lambda c: df[f"fund_7d_{c}"].iloc[i])
        gate_top[i] = best
    # Explicit object dtype: pandas 3 infers a str dtype for string
    # columns and would store the flat bars as NaN instead of None,
    # which add_signals must then treat as "no coin gated".
    df["gate_top"] = pd.Series(gate_top, index=df.index, dtype=object)
    return df


def check_predicted_agreement(
    predicted_rate: float,
    current_rate: float | None = None,
) -> bool:
    """Does the predicted funding rate agree with a short-perp carry?

    Agreement = the predicted rate is positive (longs pay shorts
    next interval, so the short perp earns) and, when a current
    realised rate is supplied, it is positive too. NaN predicted
    rates never agree.
    """
    if predicted_rate is None or np.isnan(predicted_rate):
        return False
    if predicted_rate <= 0:
        return False
    if current_rate is not None and (
        np.isnan(current_rate) or current_rate <= 0
    ):
        return False
    return True


def fetch_predicted_funding(coin: str, timeout: float = 10.0) -> float:
    """LIVE-ONLY: fetch the predicted funding rate for ``coin``.

    POSTs {"type": "predictedFunding", "coin": coin} to the
    Hyperliquid info endpoint. Returns the predicted funding rate
    as a float (per hour). NEVER called by the backtest or the unit
    tests (they mock it); live paper trading calls it once per
    entry decision. Raises ValueError on an unexpected response
    shape rather than guessing a rate.
    """
    payload = json.dumps({"type": "predictedFunding", "coin": coin}).encode()
    req = urllib.request.Request(
        HYPERLIQUID_INFO_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return parse_predicted_funding(body, coin)


def parse_predicted_funding(body, coin: str) -> float:
    """Extract the predicted funding rate from a predictedFunding reply.

    The endpoint returns a list of per-coin objects; the rate field
    is read defensively ("predictedFundingRate", then "fundingRate",
    then "funding_rate") because the field name is not pinned by a
    versioned schema. Raises ValueError if no usable rate is found.
    """
    entries = body if isinstance(body, list) else [body]
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if str(entry.get("coin", coin)) != coin:
            continue
        for key in ("predictedFundingRate", "fundingRate", "funding_rate"):
            if key in entry:
                try:
                    return float(entry[key])
                except (TypeError, ValueError):
                    continue
    raise ValueError(
        f"carry_v2: predictedFunding reply for {coin!r} has no usable "
        f"funding-rate field: {body!r}"
    )
