"""Copy simulation for the slow-copy book.

Mechanics
---------
* Only completed leader round trips (entry and exit both inside the
  window, FIFO-paired per coin per wallet — see eligibility.fifo_pair)
  on coins with local 1h candles (BTC / ETH / HYPE) enter the book.
  Other-coin round trips are out of scope: the fill-touch rule needs
  a 1h bar and the local cache only covers those three coins.
* Entries are ALO (maker) at the leader's fill price or better.
  The fill is modelled against the NEXT 1h bar after the leader's
  fill time (first bar with start > fill time):
    - 0.1% slippage cap first: if the bar's open is > 0.1% worse
      than the leader price, the leg is skipped as a miss.
    - Touch rule: a buy fills iff bar low <= leader px; a sell
      fills iff bar high >= leader px. A filled leg executes at the
      leader price (ALO at that price or better, modelled at the
      leader price — no price improvement credited).
  A leg with no next bar (fill in the last hour of the cache) is a
  miss. Missed legs cost nothing but count in the gap ledger.
* Exits mirror the leader's exit fill exactly, same fill rule.
* Fixed $1,000 notional per copied trade (leader sizes vary hugely;
  fixed size keeps the gap metric clean — see CALIBRATION.md).
* Maker fee 0.00015 per filled leg on the $1,000 notional
  ($0.15/leg). Missed legs pay no fee.
* Exit-missed trades (entry filled, exit leg missed): the follower
  is still holding at the window end, so the trade is marked at the
  window-end close (last local 1h close at or before the window
  end) and flagged ``exit_missed=True``. The mark is a valuation,
  not a trade, so no exit fee is charged on it.
* Round trips whose entry has no matching in-window close never
  enter the book (no exit to mirror); they are counted separately.
"""

from __future__ import annotations

import os

import numpy as np
import pandas as pd

COINS = ("BTC", "ETH", "HYPE")
NOTIONAL_USD = 1_000.0
MAKER_FEE_RATE = 0.00015  # per filled leg, on notional
SLIPPAGE_CAP = 0.001      # 0.1%: bar open worse than leader px -> miss


def load_local_candles(repo_root: str) -> dict[str, pd.DataFrame]:
    """Load data/candles/{BTC,ETH,HYPE}_1h.csv (deduped, sorted)."""
    out: dict[str, pd.DataFrame] = {}
    for coin in COINS:
        path = os.path.join(repo_root, "data", "candles", f"{coin}_1h.csv")
        df = pd.read_csv(path)
        df = df.drop_duplicates("t", keep="first").sort_values("t")
        df = df.reset_index(drop=True)
        out[coin] = df
    return out


def next_bar(df: pd.DataFrame, fill_ts_ms: int) -> dict | None:
    """First 1h bar starting strictly after ``fill_ts_ms``."""
    times = df["t"].to_numpy()
    idx = int(np.searchsorted(times, fill_ts_ms, side="right"))
    if idx >= len(df):
        return None
    row = df.iloc[idx]
    return {"t": int(row["t"]), "o": float(row["o"]), "h": float(row["h"]),
            "l": float(row["l"]), "c": float(row["c"])}


def last_close_at_or_before(df: pd.DataFrame, ts_ms: int) -> float | None:
    """Close of the last 1h bar starting at or before ``ts_ms``."""
    times = df["t"].to_numpy()
    idx = int(np.searchsorted(times, ts_ms, side="right")) - 1
    if idx < 0:
        return None
    return float(df.iloc[idx]["c"])


def attempt_leg(leader_px: float, side: int, bar: dict | None) -> dict:
    """Try to fill one ALO leg at the leader's price against ``bar``.

    ``side`` is +1 for a buy leg (long entry / short exit) and -1
    for a sell leg (short entry / long exit). Returns
    ``{filled, fill_px, reason}`` where reason is one of
    "filled" / "no-bar" / "slippage-cap" / "no-touch".
    """
    if bar is None:
        return {"filled": False, "fill_px": None, "reason": "no-bar"}
    # 0.1% slippage cap on the bar open, checked first. The 1e-9
    # relative epsilon keeps an open *exactly* 0.1% away from the
    # leader price (a float-boundary case) from tripping the cap.
    eps = 1e-9
    if side > 0 and bar["o"] > leader_px * (1 + SLIPPAGE_CAP) * (1 + eps):
        return {"filled": False, "fill_px": None, "reason": "slippage-cap"}
    if side < 0 and bar["o"] < leader_px * (1 - SLIPPAGE_CAP) * (1 - eps):
        return {"filled": False, "fill_px": None, "reason": "slippage-cap"}
    # Touch rule: the next bar's range must reach the leader price.
    if side > 0:
        filled = bar["l"] <= leader_px
    else:
        filled = bar["h"] >= leader_px
    if not filled:
        return {"filled": False, "fill_px": None, "reason": "no-touch"}
    return {"filled": True, "fill_px": leader_px, "reason": "filled"}


def leader_edge_usd(side: int, entry_px: float, exit_px: float,
                    notional: float = NOTIONAL_USD) -> float:
    """Leader gross edge on a fixed notional: signed $ move."""
    return side * (exit_px - entry_px) / entry_px * notional


def follower_net_usd(side: int, entry_px: float | None,
                     exit_px: float | None, legs_filled: int,
                     notional: float = NOTIONAL_USD,
                     fee_rate: float = MAKER_FEE_RATE) -> float:
    """Follower realized net $ on a fixed notional, after maker fees."""
    if entry_px is None or exit_px is None:
        return 0.0
    gross = side * (exit_px - entry_px) / entry_px * notional
    return gross - legs_filled * fee_rate * notional


def simulate(round_trips: list[dict], candles: dict[str, pd.DataFrame],
             window_end_ms: int,
             notional: float = NOTIONAL_USD,
             fee_rate: float = MAKER_FEE_RATE) -> list[dict]:
    """Simulate copying ``round_trips``. One record per round trip.

    Status values: "filled" (both legs filled), "entry-missed"
    (entry leg missed — no position taken), "exit-missed" (entry
    filled, exit leg missed — marked at the window-end close).
    """
    trades: list[dict] = []
    for rt in round_trips:
        coin = rt["coin"]
        side = rt["side"]  # +1 long, -1 short
        entry_px = rt["entry_px"]
        exit_px = rt["exit_px"]
        edge = leader_edge_usd(side, entry_px, exit_px, notional)

        entry_bar = next_bar(candles[coin], rt["entry_ts_ms"])
        entry = attempt_leg(entry_px, side, entry_bar)
        if not entry["filled"]:
            trades.append({
                "coin": coin, "side": side,
                "entry_ts_ms": rt["entry_ts_ms"],
                "exit_ts_ms": rt["exit_ts_ms"],
                "leader_entry_px": entry_px, "leader_exit_px": exit_px,
                "follower_entry_px": None, "follower_exit_px": None,
                "status": "entry-missed",
                "miss_reason": entry["reason"],
                "leader_edge_usd": edge, "follower_net_usd": 0.0,
                "gap_usd": edge, "fees_usd": 0.0,
            })
            continue

        # Exit leg: opposite direction to the entry leg.
        exit_bar = next_bar(candles[coin], rt["exit_ts_ms"])
        exit_leg = attempt_leg(exit_px, -side, exit_bar)
        if exit_leg["filled"]:
            f_exit = exit_leg["fill_px"]
            legs = 2
            status = "filled"
            miss_reason = None
        else:
            # Still holding at window end: mark at window-end close.
            f_exit = last_close_at_or_before(candles[coin], window_end_ms)
            legs = 1  # only the entry leg traded; the mark is not a trade
            status = "exit-missed"
            miss_reason = exit_leg["reason"]
        net = follower_net_usd(side, entry["fill_px"], f_exit, legs,
                               notional, fee_rate)
        trades.append({
            "coin": coin, "side": side,
            "entry_ts_ms": rt["entry_ts_ms"],
            "exit_ts_ms": rt["exit_ts_ms"],
            "leader_entry_px": entry_px, "leader_exit_px": exit_px,
            "follower_entry_px": entry["fill_px"],
            "follower_exit_px": f_exit,
            "status": status,
            "miss_reason": miss_reason,
            "leader_edge_usd": edge, "follower_net_usd": net,
            "gap_usd": edge - net,
            "fees_usd": legs * fee_rate * notional,
        })
    return trades
