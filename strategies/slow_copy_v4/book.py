"""Copy simulation for the slow-copy book v4 (batch 60).

Mechanics — one change vs batches 57-59, everything else
unchanged so books stay comparable:

* The fill rule is the queue-aware trade-through model from
  :mod:`strategies.slow_copy_v4.fill_model` (strict
  ``low < L`` / ``high > L`` within 3 bars; a touch does NOT
  fill), replacing the touch rule (``low <= L``) of
  ``slow_copy_book.book``. The 0.1% slippage cap is still
  checked first, per bar.
* Every trade record carries its ``wallet`` label, so the gap
  ledger can attribute gaps per wallet (v3's pooled ledger
  could not).

Unchanged from batches 57-59:

* Only completed leader round trips (entry and exit both
  inside the window, FIFO-paired per coin per wallet) on coins
  with local 1h candles (BTC / ETH / HYPE) enter the book.
  Other-coin round trips are out of scope and counted, not
  missed.
* Entries are ALO (maker) at the leader's fill price or better;
  a filled leg executes at the leader price (no price
  improvement credited). Exits mirror the leader's exit fill
  exactly, same fill rule.
* Fixed $1,000 notional per copied trade; maker fee 0.00015
  per filled leg ($0.15/leg). Missed legs pay no fee.
* Exit-missed trades (entry filled, exit leg missed): the
  follower is still holding at the window end, so the trade is
  marked at the window-end close (last local 1h close at or
  before the window end) and flagged ``exit_missed=True``. The
  mark is a valuation, not a trade, so no exit fee is charged
  on it — but the exit fee that WILL be due when the lot
  eventually closes is carried as ``exit_fee_reserve_usd``
  ($0.15) on the trade record, so the ledger can account for
  it explicitly instead of silently (see gap_ledger.py for
  the v3 reconciliation: v3 realized -$461.95 vs filled-frame
  -$380.80 = $81.15 = 541 x $0.15 entry-leg fees on open lots).
* Round trips whose entry has no matching in-window close
  never enter the book (no exit to mirror); counted separately.
"""

from __future__ import annotations

import pandas as pd

from strategies.slow_copy_book.book import (  # noqa: F401  (re-exported)
    COINS,
    MAKER_FEE_RATE,
    NOTIONAL_USD,
    SLIPPAGE_CAP,
    follower_net_usd,
    last_close_at_or_before,
    leader_edge_usd,
    load_local_candles,
)
from strategies.slow_copy_v4 import fill_model as FM

__all__ = [
    "COINS",
    "NOTIONAL_USD",
    "MAKER_FEE_RATE",
    "SLIPPAGE_CAP",
    "PATIENCE_BARS",
    "load_local_candles",
    "last_close_at_or_before",
    "leader_edge_usd",
    "follower_net_usd",
    "simulate",
]

PATIENCE_BARS = FM.PATIENCE_BARS


def simulate(round_trips: list[dict], candles: dict[str, pd.DataFrame],
             window_end_ms: int,
             notional: float = NOTIONAL_USD,
             fee_rate: float = MAKER_FEE_RATE) -> list[dict]:
    """Simulate copying ``round_trips`` (each carrying a
    ``wallet`` label). One record per round trip.

    Status values: "filled" (both legs filled), "entry-missed"
    (entry leg missed — no position taken), "exit-missed" (entry
    filled, exit leg missed — marked at the window-end close).
    Each record also carries ``entry_bar_index`` /
    ``exit_bar_index`` (which patience bar filled, None when the
    leg missed) and, for exit-missed trades,
    ``exit_fee_reserve_usd`` (the $0.15 maker fee still to pay
    when the open lot eventually closes).
    """
    trades: list[dict] = []
    for rt in round_trips:
        coin = rt["coin"]
        side = rt["side"]  # +1 long, -1 short
        entry_px = rt["entry_px"]
        exit_px = rt["exit_px"]
        wallet = rt.get("wallet", "")
        edge = leader_edge_usd(side, entry_px, exit_px, notional)

        entry_bars = FM.bars_after(candles[coin], rt["entry_ts_ms"])
        entry = FM.attempt_leg(entry_px, side, entry_bars)
        if not entry["filled"]:
            trades.append({
                "wallet": wallet,
                "coin": coin, "side": side,
                "entry_ts_ms": rt["entry_ts_ms"],
                "exit_ts_ms": rt["exit_ts_ms"],
                "leader_entry_px": entry_px, "leader_exit_px": exit_px,
                "follower_entry_px": None, "follower_exit_px": None,
                "status": "entry-missed",
                "miss_reason": entry["reason"],
                "entry_bar_index": None, "exit_bar_index": None,
                "leader_edge_usd": edge, "follower_net_usd": 0.0,
                "gap_usd": edge, "fees_usd": 0.0,
                "exit_fee_reserve_usd": 0.0,
            })
            continue

        # Exit leg: opposite direction to the entry leg.
        exit_bars = FM.bars_after(candles[coin], rt["exit_ts_ms"])
        exit_leg = FM.attempt_leg(exit_px, -side, exit_bars)
        if exit_leg["filled"]:
            f_exit = exit_leg["fill_px"]
            legs = 2
            status = "filled"
            miss_reason = None
            exit_fee_reserve = 0.0
        else:
            # Still holding at window end: mark at window-end close.
            f_exit = last_close_at_or_before(candles[coin], window_end_ms)
            legs = 1  # only the entry leg traded; the mark is not a trade
            status = "exit-missed"
            miss_reason = exit_leg["reason"]
            exit_fee_reserve = fee_rate * notional
        net = follower_net_usd(side, entry["fill_px"], f_exit, legs,
                               notional, fee_rate)
        trades.append({
            "wallet": wallet,
            "coin": coin, "side": side,
            "entry_ts_ms": rt["entry_ts_ms"],
            "exit_ts_ms": rt["exit_ts_ms"],
            "leader_entry_px": entry_px, "leader_exit_px": exit_px,
            "follower_entry_px": entry["fill_px"],
            "follower_exit_px": f_exit,
            "status": status,
            "miss_reason": miss_reason,
            "entry_bar_index": entry["bar_index"],
            "exit_bar_index": exit_leg["bar_index"],
            "leader_edge_usd": edge, "follower_net_usd": net,
            "gap_usd": edge - net,
            "fees_usd": legs * fee_rate * notional,
            "exit_fee_reserve_usd": exit_fee_reserve,
        })
    return trades
