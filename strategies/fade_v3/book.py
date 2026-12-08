"""Capped inverted-mirror fade book (fade_v3).

Adapted from ``strategies.fade_v2.book`` -- same inverted-mirror
mechanics, same dir-based fill signing, same partial-close tracking
fix -- with the two caps batch 58's book lacked:

* MAX_OPEN_LOTS (50): the book as a whole never holds more than 50
  open fade lots at once. Batch 58's book ended with 220 open lots
  ($110,000 notional, unrealised -$1,363.84) because it opened a
  fresh $500 lot per leader open with no cap. A new fade entry is
  SKIPPED (counted as ``entries_capped_open_lots``, never chased)
  while the book is at the cap; entries resume as lots close.
* MAX_WALLET_SHARE (0.25): no single wallet may contribute more
  than 25% of the book's faded trades (entries). Enforced at entry
  time once at least FOUR wallets have opened lots and the book has
  >= 8 entries (warm-up so the first entries are not blocked by
  arithmetic); blocked entries are counted as
  ``entries_capped_wallet_share``. The four-wallet floor is a
  pigeonhole constraint: with fewer than four active wallets the
  25% shares cannot sum to 100%, so the cap is unsatisfiable and
  does not bind -- a two- or three-wallet book is protected instead
  by the ex-top-wallet gate (see ``simulate_book``), which reports
  the book net with the top wallet removed. The cap also only
  bounds growth AFTER it activates: entries opened during the
  warm-up can leave a wallet above 25% at the end, which is why
  the ex-top-wallet gate -- not the cap -- is the final arbiter.

Because the 50-lot cap is book-wide, the simulation runs all
eligible wallets through ONE shared engine in time order
(``simulate_book``); ``simulate_fade`` is the single-wallet
convenience wrapper over the same engine. Per-(wallet, coin)
leader positions and fade lots are tracked separately; only the
caps are shared. Both entry points share one per-fill code path
(``_FadeEngine.process_fill``) so the caps behave identically in
either mode.

Mechanics (unchanged from fade_v2):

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

Leader positions are decomposed per (wallet, coin) from the fill
stream: a fill's signed size against the running position splits
into a close portion (opposite direction, up to the open position)
and an open portion (same direction, or the flip remainder). The
running position is seeded from the ``startPosition`` of the
wallet's first in-window fill per coin, so closes of pre-window
positions are recognised and correctly produce no fade exit (there
is no fade lot to close).
"""

import numpy as np
import pandas as pd

from .eligibility import parse_fill_dir

NOTIONAL_USD = 500.0        # fixed notional per faded trade (half size)
MAKER_FEE_RATE = 0.00015    # per side, on the filled leg's notional
SLIPPAGE_CAP = 0.001        # 0.1% adverse slippage cap on fill prices
CANDLE_COINS = ("BTC", "ETH", "HYPE")

MAX_OPEN_LOTS = 50          # book-wide cap on concurrent open fade lots
MAX_WALLET_SHARE = 0.25     # max share of faded trades from one wallet
MIN_ENTRIES_FOR_SHARE_CAP = 8  # warm-up before the share cap applies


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


def _empty_counters(n_fills=0):
    return {
        "fills_in_window": n_fills,
        "skipped_no_candles": 0,   # fills in coins without 1h candles
        "entries_attempted": 0,
        "entries_filled": 0,
        "entries_missed": 0,
        "entries_capped_open_lots": 0,  # v3: at the 50-lot book cap
        "entries_capped_wallet_share": 0,  # v3: over the 25% wallet cap
        "exits_filled": 0,
        "exits_skipped_no_lot": 0,  # leader closed a pre-window / missed position
        "position_mismatches": 0,   # startPosition disagrees with tracked position
    }


class _FadeEngine:
    """Shared fade engine: per-(wallet, coin) positions and lots,
    book-wide caps. One engine drives ``simulate_book`` (all wallets
    in time order) or a single ``simulate_fade`` call."""

    def __init__(self, candle_index, start_ms, end_ms,
                 notional=NOTIONAL_USD,
                 max_open_lots=MAX_OPEN_LOTS,
                 wallet_share_cap=MAX_WALLET_SHARE):
        self.candle_index = candle_index
        self.start_ms = start_ms
        self.end_ms = end_ms
        self.notional = notional
        self.max_open_lots = max_open_lots
        self.wallet_share_cap = wallet_share_cap
        self.position = {}    # (wallet, coin) -> leader signed position
        self.fade_lots = {}   # (wallet, coin) -> list of open fade lots
        self.trades = []      # closed faded trades (all wallets)
        self.open_total = 0   # open fade lots across the whole book
        self.peak_open_lots = 0
        self.entries_by_wallet = {}  # wallet -> faded entries opened
        self.total_entries = 0
        self.counters = {}    # wallet -> counters dict

    # -- caps -------------------------------------------------------

    def _share_cap_blocks(self, wallet):
        """Would opening one more lot for ``wallet`` breach the 25%
        share cap? The cap applies only once >= 4 wallets have
        opened lots and the book has >= 8 entries (warm-up); with
        fewer than four active wallets the 25% shares cannot sum to
        100%, so the cap is unsatisfiable and does not bind -- the
        ex-top-wallet gate catches that case instead."""
        if self.wallet_share_cap is None:
            return False
        if self.total_entries < MIN_ENTRIES_FOR_SHARE_CAP:
            return False
        active = sum(1 for n in self.entries_by_wallet.values() if n > 0)
        if active < 4:
            return False
        mine = self.entries_by_wallet.get(wallet, 0)
        return ((mine + 1) / (self.total_entries + 1)
                > self.wallet_share_cap)

    def _ensure_wallet(self, label):
        if label not in self.counters:
            self.counters[label] = _empty_counters()
        return self.counters[label]

    # -- the single per-fill code path -------------------------------

    def process_fill(self, label, f):
        """Process one dir-parsed, in-window fill for ``label``."""
        counters = self._ensure_wallet(label)
        counters["fills_in_window"] += 1
        coin = f["coin"]
        if coin not in CANDLE_COINS:
            counters["skipped_no_candles"] += 1
            return
        key = (label, coin)
        if key not in self.position:
            # Seed from the first in-window fill's startPosition.
            self.position[key] = f["startPosition"]
            self.fade_lots[key] = []
        pos = self.position[key]
        # Sanity: the fill's own startPosition should match tracking.
        if abs(f["startPosition"] - pos) > 1e-9:
            counters["position_mismatches"] += 1
            pos = f["startPosition"]
        delta = f["signed"] * f["sz"]
        queue = self.fade_lots[key]

        # --- close portion: leader reduces / flips the position.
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
                self.trades.append({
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
                self.open_total -= 1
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
                # position, or an entry we missed / capped).
                # Nothing to close.
                counters["exits_skipped_no_lot"] += 1
            delta = delta - close_sz * (1 if delta > 0 else -1)
            # Remaining leader position after the close: 0 on a full
            # close or a flip, |pos| - close_sz (same sign) on a
            # PARTIAL close. (Batch 57's book unconditionally set
            # pos = 0.0 here, losing the remainder on partial
            # closes; fixed in the fade_v2 copy.)
            pos = pos - close_sz * (1 if pos > 0 else -1)

        # --- open portion: leader adds in the same direction (or flips).
        if abs(delta) > 1e-12:
            counters["entries_attempted"] += 1
            fade_side = -f["signed"]  # opposite of the leader
            # v3 caps, checked BEFORE the touch test: a capped entry
            # is neither filled nor missed.
            if self.open_total >= self.max_open_lots:
                counters["entries_capped_open_lots"] += 1
            elif self._share_cap_blocks(label):
                counters["entries_capped_wallet_share"] += 1
            else:
                nxt = self.candle_index.next_bar(coin, f["time"])
                if (nxt is not None
                        and entry_touched(fade_side, f["px"], nxt)):
                    fill_px = apply_slippage_cap(fade_side, f["px"])
                    size = self.notional / fill_px
                    queue.append({
                        "fade_side": fade_side,
                        "entry_time": f["time"],
                        "entry_px": fill_px,
                        "sz": size,
                        "notional": self.notional,
                    })
                    counters["entries_filled"] += 1
                    self.open_total += 1
                    if self.open_total > self.peak_open_lots:
                        self.peak_open_lots = self.open_total
                    self.entries_by_wallet[label] = (
                        self.entries_by_wallet.get(label, 0) + 1)
                    self.total_entries += 1
                else:
                    counters["entries_missed"] += 1
            pos = pos + delta
        self.position[key] = pos

    def process_wallet(self, label, raw_fills):
        """Process one wallet's raw fills (parsed + window-filtered)."""
        fills = [parse_fill_dir(f) for f in raw_fills]
        fills = [f for f in fills
                 if self.start_ms <= f["time"] < self.end_ms]
        fills.sort(key=lambda f: f["time"])
        for f in fills:
            self.process_fill(label, f)

    def process_merged(self, wallet_fills):
        """Process {label: raw fills} merged in time order (label
        breaks ties, so the run is deterministic). This is the
        book path: caps see the true cross-wallet time order."""
        parsed = []
        for label, raw in wallet_fills.items():
            for f in raw:
                pf = parse_fill_dir(f)
                if self.start_ms <= pf["time"] < self.end_ms:
                    parsed.append((label, pf))
        parsed.sort(key=lambda item: (item[1]["time"], item[0]))
        for label, f in parsed:
            self.process_fill(label, f)

    # -- window end ---------------------------------------------------

    def open_lots(self):
        """Open fade lots at window end, marked to market at the last
        1h close (memo, not closed)."""
        out = []
        for (label, coin), queue in self.fade_lots.items():
            last = self.candle_index.last_close(coin, self.end_ms - 1)
            for lot in queue:
                if last is None:
                    mtm = None
                elif lot["fade_side"] < 0:
                    mtm = lot["sz"] * (lot["entry_px"] - last)
                else:
                    mtm = lot["sz"] * (last - lot["entry_px"])
                out.append({
                    "wallet": label, "coin": coin,
                    "fade_side": lot["fade_side"],
                    "entry_time": lot["entry_time"],
                    "entry_px": lot["entry_px"],
                    "sz": lot["sz"], "notional": lot["notional"],
                    "mark_close": last, "unrealised": mtm,
                })
        return out


def simulate_fade(label, raw_fills, candle_index,
                  start_ms, end_ms,
                  notional=NOTIONAL_USD,
                  max_open_lots=MAX_OPEN_LOTS,
                  wallet_share_cap=MAX_WALLET_SHARE):
    """Simulate the fade book for one wallet over [start_ms, end_ms).

    ``raw_fills`` are raw Hyperliquid fill dicts (parsed here with
    the dir-based sign -- see module docstring).
    Returns (summary, trades, open_lots) where trades is a list of
    closed faded trades and open_lots the fade lots still open at
    window end (marked to market at the last 1h close).
    """
    engine = _FadeEngine(candle_index, start_ms, end_ms, notional,
                         max_open_lots, wallet_share_cap)
    engine.process_wallet(label, raw_fills)
    lots = engine.open_lots()
    summary = summarise(label, engine.trades, lots,
                        engine.counters[label])
    return summary, engine.trades, lots


def simulate_book(wallet_fills, candle_index, start_ms, end_ms,
                  notional=NOTIONAL_USD,
                  max_open_lots=MAX_OPEN_LOTS,
                  wallet_share_cap=MAX_WALLET_SHARE):
    """Simulate the capped fade book for all eligible wallets.

    ``wallet_fills`` is {label: raw fills}. All wallets' fills are
    merged in time order and run through ONE shared engine, so the
    50-lot book-wide cap and the 25% wallet-share cap are enforced
    across wallets, not per wallet. Returns (combined, per_wallet,
    all_trades, open_lots, ex_top_wallet) where ``combined`` is the
    book summary (with ``profit_factor`` recomputed from the
    combined trade list), ``per_wallet`` is a list of per-wallet
    summaries, and ``ex_top_wallet`` is the book with the
    top-net-contributing wallet's trades removed
    ({wallet, n_trades, net, gross, fees}).
    """
    engine = _FadeEngine(candle_index, start_ms, end_ms, notional,
                         max_open_lots, wallet_share_cap)
    engine.process_merged(wallet_fills)
    lots = engine.open_lots()
    per_wallet = []
    for label in wallet_fills:
        w_trades = [t for t in engine.trades if t["wallet"] == label]
        w_lots = [lot for lot in lots if lot["wallet"] == label]
        per_wallet.append(summarise(
            label, w_trades, w_lots, engine.counters[label]))
    combined = combine_summaries(per_wallet)
    combined["peak_open_lots"] = engine.peak_open_lots
    combined["max_open_lots_cap"] = max_open_lots
    combined["wallet_share_cap"] = wallet_share_cap
    if engine.trades:
        wins = sum(t["net"] for t in engine.trades if t["net"] > 0)
        losses = sum(t["net"] for t in engine.trades if t["net"] <= 0)
        combined["profit_factor"] = (
            wins / abs(losses) if losses < 0 else
            (float("inf") if wins > 0 else 0.0))
        combined["win_rate"] = (
            sum(1 for t in engine.trades if t["net"] > 0)
            / len(engine.trades))
    else:
        combined["profit_factor"] = 0.0
    # Ex-top-wallet: remove the single largest net contributor.
    by_wallet_net = {}
    by_wallet_n = {}
    for t in engine.trades:
        by_wallet_net[t["wallet"]] = (
            by_wallet_net.get(t["wallet"], 0.0) + t["net"])
        by_wallet_n[t["wallet"]] = by_wallet_n.get(t["wallet"], 0) + 1
    if by_wallet_net:
        top_wallet = max(by_wallet_net, key=lambda w: by_wallet_net[w])
        ex_top = {
            "wallet": top_wallet,
            "n_trades": combined["n_trades"] - by_wallet_n[top_wallet],
            "net": combined["net"] - by_wallet_net[top_wallet],
            "gross": combined["gross"] - sum(
                t["gross"] for t in engine.trades
                if t["wallet"] == top_wallet),
            "fees": combined["fees"] - sum(
                t["fees"] for t in engine.trades
                if t["wallet"] == top_wallet),
            "top_wallet_net": by_wallet_net[top_wallet],
            "top_wallet_n_trades": by_wallet_n[top_wallet],
        }
    else:
        ex_top = {"wallet": None, "n_trades": 0, "net": 0.0,
                  "gross": 0.0, "fees": 0.0, "top_wallet_net": 0.0,
                  "top_wallet_n_trades": 0}
    return combined, per_wallet, engine.trades, lots, ex_top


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
    # combined trade list (see simulate_book), never from summaries.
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
