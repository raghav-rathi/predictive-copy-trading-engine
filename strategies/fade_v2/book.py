"""Inverted-mirror fade book (fade_v2).

Copied-and-adapted from ``strategies.fade_loser_book.book`` -- the
ONE change is the fill-sign convention. The batch-57 book signs
fills from ``side`` ("A" = buy); that is backwards (see
``eligibility.DIR_SIGN`` and CALIBRATION.md: side-based signs
reproduce the exchange-reported ``startPosition`` on only 95 of
81,407 BTC/ETH/HYPE fills, dir-based signs on 81,355). With
side-signs the book's open/close decomposition is inverted for
maker fills -- a leader "Close Long" (side "A") would be treated
as an open, opening a fade lot instead of closing one. This copy
parses fills with ``eligibility.parse_fill_dir`` and is otherwise
identical to batch 57:

For each fade-eligible wallet, take the OPPOSITE side of the leader's
fills inside the simulation window:

* Leader opens long  -> we SHORT; leader opens short -> we LONG.
* Entry: ALO (maker) limit at the leader's fill price, inverted.
  Copy latency is one 1h bar: the order is live for the NEXT 1h bar
  and fills iff that bar's range touches the entry price (high >= px
  for a short, low <= px for a long). Otherwise the entry is MISSED:
  counted, never chased.
* Fill price: the limit price worsened by the 0.1% slippage cap
  (short at px * 0.999, long at px * 1.001). A maker limit filled at
  its own price pays no slippage; the cap is the conservative adverse
  case, applied uniformly.
* Exit: mirrored-inverted exactly when the leader exits, at the
  leader's exit fill price with the same 0.1% adverse cap. No touch
  test on exits: the leader's own fill proves the price traded.
* Size: HALF SIZE -- fixed $500 notional per faded trade.
* Costs: maker fee 0.015%/side on each filled leg (entry notional
  and exit notional separately).

Only BTC/ETH/HYPE fills can be faded: the fill-touch rule needs the
local 1h candle cache, which covers only those three coins. Fills in
other coins are counted as skipped-by-coin.

Leader positions are decomposed per coin from the fill stream: a
fill's signed size against the running position splits into a close
portion (opposite direction, up to the open position) and an open
portion (same direction, or the flip remainder). The running position
is seeded from the ``startPosition`` of the wallet's first in-window
fill per coin, so closes of pre-window positions are recognised and
correctly produce no fade exit (there is no fade lot to close).
"""

import numpy as np
import pandas as pd

from .eligibility import parse_fill_dir

NOTIONAL_USD = 500.0        # fixed notional per faded trade (half size)
MAKER_FEE_RATE = 0.00015    # per side, on the filled leg's notional
SLIPPAGE_CAP = 0.001        # 0.1% adverse slippage cap on fill prices
CANDLE_COINS = ("BTC", "ETH", "HYPE")


def load_candles_1h(path):
    """Load a local 1h candle CSV (columns t,o,h,l,c,v; t in ms)."""
    df = pd.read_csv(path)
    df = df.set_index("t").sort_index()
    return df


class CandleIndex:
    """Next-1h-bar lookup per coin for the entry touch rule."""

    def __init__(self, candles_by_coin):
        self._bars = {}
        for coin, df in candles_by_coin.items():
            idx = np.asarray(df.index.values, dtype=np.int64)
            self._bars[coin] = (
                idx,
                np.asarray(df["h"].values, dtype=float),
                np.asarray(df["l"].values, dtype=float),
                np.asarray(df["c"].values, dtype=float),
            )

    def next_bar(self, coin, t_ms):
        """First 1h bar with open time > t_ms, as (t, high, low, close).

        Returns None when the coin has no later bar in the cache.
        """
        entry = self._bars.get(coin)
        if entry is None:
            return None
        idx, highs, lows, closes = entry
        i = np.searchsorted(idx, t_ms, side="right")
        if i >= len(idx):
            return None
        return (int(idx[i]), float(highs[i]), float(lows[i]), float(closes[i]))

    def last_close(self, coin, t_ms):
        """Close of the last 1h bar with open time <= t_ms, or None."""
        entry = self._bars.get(coin)
        if entry is None:
            return None
        idx, _, _, closes = entry
        i = np.searchsorted(idx, t_ms, side="right") - 1
        if i < 0:
            return None
        return float(closes[i])


def entry_touched(fade_side, entry_px, next_bar):
    """Did the next 1h bar's range touch the inverted entry price?

    fade_side -1 = we short (leader bought): filled iff bar high >= px.
    fade_side +1 = we long (leader sold): filled iff bar low <= px.
    """
    _, high, low, _ = next_bar
    if fade_side < 0:
        return high >= entry_px
    return low <= entry_px


def apply_slippage_cap(fade_side, px):
    """Fill price with the 0.1% adverse slippage cap applied."""
    if fade_side < 0:  # short: adverse is a lower fill price
        return px * (1.0 - SLIPPAGE_CAP)
    return px * (1.0 + SLIPPAGE_CAP)


def simulate_fade(label, raw_fills, candle_index,
                  start_ms, end_ms,
                  notional=NOTIONAL_USD):
    """Simulate the fade book for one wallet over [start_ms, end_ms).

    ``raw_fills`` are raw Hyperliquid fill dicts (parsed here with
    the dir-based sign -- see module docstring).
    Returns (summary, trades, open_lots) where trades is a list of
    closed faded trades and open_lots the fade lots still open at
    window end (marked to market at the last 1h close).
    """
    fills = [parse_fill_dir(f) for f in raw_fills]
    fills = [f for f in fills if start_ms <= f["time"] < end_ms]
    fills.sort(key=lambda f: f["time"])

    position = {}      # coin -> leader signed position at window start
    fade_lots = {}     # coin -> list of open fade lots (FIFO)
    trades = []
    counters = {
        "fills_in_window": len(fills),
        "skipped_no_candles": 0,   # fills in coins without 1h candles
        "entries_attempted": 0,
        "entries_filled": 0,
        "entries_missed": 0,
        "exits_filled": 0,
        "exits_skipped_no_lot": 0,  # leader closed a pre-window / missed position
        "position_mismatches": 0,   # startPosition disagrees with tracked position
    }

    for f in fills:
        coin = f["coin"]
        if coin not in CANDLE_COINS:
            counters["skipped_no_candles"] += 1
            continue
        if coin not in position:
            # Seed from the first in-window fill's startPosition.
            position[coin] = f["startPosition"]
            fade_lots[coin] = []
        pos = position[coin]
        # Sanity: the fill's own startPosition should match tracking.
        if abs(f["startPosition"] - pos) > 1e-9:
            counters["position_mismatches"] += 1
            pos = f["startPosition"]
        delta = f["signed"] * f["sz"]
        queue = fade_lots[coin]

        # --- close portion: leader reduces / flips the position.
        # The fade position mirrors the leader's position scaled to a
        # fixed $500 notional, so a leader close of fraction
        # close_sz / |pos| closes the same fraction of the fade lots
        # (FIFO). A full leader close therefore closes the fade lots
        # exactly -- no dust left from the slippage-cap price gap.
        if pos != 0.0 and (pos > 0) != (delta > 0):
            close_sz = min(abs(delta), abs(pos))
            close_frac = close_sz / abs(pos)
            need = close_frac * sum(lot["sz"] for lot in queue)
            closed_any = False
            while need > 1e-12 and queue:
                lot = queue[0]
                take = min(lot["sz"], need)
                exit_px = apply_slippage_cap(lot["fade_side"], f["px"])
                exit_notional = take * exit_px
                if lot["fade_side"] < 0:  # we are short
                    gross = take * (lot["entry_px"] - exit_px)
                else:                      # we are long
                    gross = take * (exit_px - lot["entry_px"])
                fee_in = MAKER_FEE_RATE * lot["notional"] * (
                    take / lot["sz"])
                fee_out = MAKER_FEE_RATE * exit_notional
                trades.append({
                    "wallet": label, "coin": coin,
                    "fade_side": lot["fade_side"],
                    "entry_time": lot["entry_time"],
                    "exit_time": f["time"],
                    "entry_px": lot["entry_px"],
                    "exit_px": exit_px,
                    "sz": take,
                    "notional": lot["notional"] * (take / lot["sz"]),
                    "gross": gross,
                    "fees": fee_in + fee_out,
                    "net": gross - fee_in - fee_out,
                })
                counters["exits_filled"] += 1
                closed_any = True
                if lot["sz"] <= take + 1e-12:
                    queue.pop(0)
                else:
                    # Partial close of this lot: scale its notional to
                    # the remaining size so later exits fee correctly.
                    remaining_frac = (lot["sz"] - take) / lot["sz"]
                    lot["notional"] *= remaining_frac
                    lot["sz"] -= take
                need -= take
            if close_sz > 1e-12 and not closed_any:
                # Leader closed size we never faded (pre-window
                # position, or an entry we missed). Nothing to close.
                counters["exits_skipped_no_lot"] += 1
            delta = delta - close_sz * (1 if delta > 0 else -1)
            # Remaining leader position after the close: 0 on a full
            # close or a flip, |pos| - close_sz (same sign) on a
            # PARTIAL close. (Batch 57's book unconditionally set
            # pos = 0.0 here, which lost the remainder on partial
            # closes and made every next fill of that coin count a
            # spurious position_mismatch; the per-fill re-anchor to
            # startPosition kept the fade economics right, but the
            # tracking was wrong. Fixed in this copy.)
            pos = pos - close_sz * (1 if pos > 0 else -1)

        # --- open portion: leader adds in the same direction (or flips).
        if abs(delta) > 1e-12:
            counters["entries_attempted"] += 1
            fade_side = -f["signed"]  # opposite of the leader
            nxt = candle_index.next_bar(coin, f["time"])
            if nxt is not None and entry_touched(fade_side, f["px"], nxt):
                fill_px = apply_slippage_cap(fade_side, f["px"])
                size = notional / fill_px
                queue.append({
                    "fade_side": fade_side,
                    "entry_time": f["time"],
                    "entry_px": fill_px,
                    "sz": size,
                    "notional": notional,
                })
                counters["entries_filled"] += 1
            else:
                counters["entries_missed"] += 1
            pos = pos + delta
        position[coin] = pos

    # --- window end: mark open fade lots to market (memo, not closed).
    open_lots = []
    for coin, queue in fade_lots.items():
        last = candle_index.last_close(coin, end_ms - 1)
        for lot in queue:
            if last is None:
                mtm = None
            elif lot["fade_side"] < 0:
                mtm = lot["sz"] * (lot["entry_px"] - last)
            else:
                mtm = lot["sz"] * (last - lot["entry_px"])
            open_lots.append({
                "wallet": label, "coin": coin,
                "fade_side": lot["fade_side"],
                "entry_time": lot["entry_time"],
                "entry_px": lot["entry_px"],
                "sz": lot["sz"], "notional": lot["notional"],
                "mark_close": last, "unrealised": mtm,
            })

    summary = summarise(label, trades, open_lots, counters)
    return summary, trades, open_lots


def summarise(label, trades, open_lots, counters):
    """Aggregate a closed-trade list into the book summary."""
    n = len(trades)
    gross = sum(t["gross"] for t in trades)
    fees = sum(t["fees"] for t in trades)
    net = gross - fees
    wins = [t for t in trades if t["net"] > 0]
    losses = [t for t in trades if t["net"] <= 0]
    win_gross = sum(t["net"] for t in wins)
    loss_gross = sum(t["net"] for t in losses)
    pf = (win_gross / abs(loss_gross)) if loss_gross < 0 else (
        float("inf") if win_gross > 0 else 0.0)
    return {
        "wallet": label,
        "n_trades": n,
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": (len(wins) / n) if n else 0.0,
        "gross": gross,
        "fees": fees,
        "net": net,
        "profit_factor": pf,
        "expectancy": (net / n) if n else 0.0,
        "open_lots": len(open_lots),
        "open_unrealised": sum(
            lot["unrealised"] for lot in open_lots
            if lot["unrealised"] is not None),
        "counters": counters,
    }


def combine_summaries(summaries):
    """Combine per-wallet summaries into one book summary."""
    n = sum(s["n_trades"] for s in summaries)
    gross = sum(s["gross"] for s in summaries)
    fees = sum(s["fees"] for s in summaries)
    net = gross - fees
    wins = sum(s["wins"] for s in summaries)
    # NOTE: profit factor is NOT additive -- recompute it from the
    # combined trade list (see run_backtest.py), never from summaries.
    return {
        "n_trades": n,
        "wins": wins,
        "losses": sum(s["losses"] for s in summaries),
        "win_rate": (wins / n) if n else 0.0,
        "gross": gross,
        "fees": fees,
        "net": net,
        "expectancy": (net / n) if n else 0.0,
        "open_lots": sum(s["open_lots"] for s in summaries),
        "open_unrealised": sum(s["open_unrealised"] for s in summaries),
    }
