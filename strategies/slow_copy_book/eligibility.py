"""Wallet eligibility screening for the slow-copy book.

A wallet is copy-eligible iff ALL of the following hold over the
lookback window (fills inside the window, from ``userFills``):

1. Notional-weighted signed markouts at 60s AND 10min are > 0.
   Markout definition (same as the markout-scorer replication of
   Zhai, https://arxiv.org/pdf/2608.04373v2.pdf)::

       markout_bp = side_sign * (px(t + horizon) - px) / px * 10_000

   where ``side_sign`` is +1 for a buy (Open Long / Close Short) and
   -1 for a sell (Open Short / Close Long), and ``px(t + horizon)``
   is the close of the 1m candle containing t + horizon. The
   notional-weighted mean across fills is reported per horizon.
   This module implements its own small markout helper; it does not
   import the markout_scorer strategy dir.
2. Max drawdown of the cumulative net-PnL curve < 30%. Net PnL per
   close fill is ``closedPnl - fee`` (Hyperliquid fill fields).
   Fills-only: open positions are NOT marked to market, so this is a
   lower bound on the true drawdown.
3. Median hold >= 4h. Holds come from FIFO pairing of closes to
   opens per coin per wallet (see :func:`fifo_pair`). Each close
   fill contributes one size-weighted hold; the median is across
   close fills.
4. >= 50 trades (fills) in the lookback.
5. No single coin > 80% of notional volume.

A wallet also needs >= 10 realized closes (otherwise the median
hold is meaningless) and >= 50% markout notional coverage
(otherwise the markout gates are not evidence).

No network access in this module: fills and 1m candles are passed
in by the caller (see run_backtest.py).
"""

from __future__ import annotations

import bisect
from collections import defaultdict, deque

import numpy as np

# --- Eligibility thresholds (rationale in CALIBRATION.md) -----------------
MIN_TRADES = 50            # fills in the lookback
MIN_CLOSES = 10            # realized closes needed for a median hold
MIN_MARKOUT_COVERAGE = 0.50  # fraction of fill notional with a markout
MAX_DRAWDOWN_PCT = 30.0    # max peak-to-trough decline of cum net PnL
MIN_MEDIAN_HOLD_H = 4.0    # hours
MAX_COIN_SHARE = 0.80      # max notional share of any single coin
MARKOUT_HORIZONS_S = (60, 600)


# --- Fill helpers ----------------------------------------------------------

def _num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def fill_time_ms(fill: dict) -> int:
    try:
        return int(float(fill.get("time", 0) or 0))
    except (TypeError, ValueError):
        return 0


def fill_price(fill: dict) -> float:
    return _num(fill.get("px"), 0.0)


def fill_size(fill: dict) -> float:
    return abs(_num(fill.get("sz"), 0.0))


def fill_notional(fill: dict) -> float:
    return abs(fill_price(fill) * _num(fill.get("sz"), 0.0))


def fill_dir(fill: dict) -> str:
    return str(fill.get("dir", "") or "")


def is_open(fill: dict) -> bool:
    return fill_dir(fill).startswith("Open")


def is_close(fill: dict) -> bool:
    return fill_dir(fill).startswith("Close")


def side_sign(fill: dict) -> int:
    """+1 for a buy, -1 for a sell, 0 when direction is unreadable.

    Primary source is ``dir`` ("Open Long" / "Close Short" are buys;
    "Open Short" / "Close Long" are sells). Falls back to
    Hyperliquid ``side``: "B" (bid) = buy, "A" (ask) = sell.
    """
    direction = fill_dir(fill)
    if "Long" in direction:
        return 1 if direction.startswith("Open") else -1
    if "Short" in direction:
        return -1 if direction.startswith("Open") else 1
    side = str(fill.get("side", "") or "").upper()
    if side == "B":
        return 1
    if side == "A":
        return -1
    return 0


def position_sign(fill: dict) -> int:
    """+1 for a long position leg, -1 for a short position leg."""
    direction = fill_dir(fill)
    if "Long" in direction:
        return 1
    if "Short" in direction:
        return -1
    return side_sign(fill)


def fill_net_pnl(fill: dict) -> float | None:
    """Net realized PnL of a close fill: closedPnl - fee.

    Returns None when closedPnl is absent/non-numeric (open fills
    carry closedPnl 0, which is numeric and fine).
    """
    raw = fill.get("closedPnl", fill.get("pnl"))
    if raw is None:
        return None
    try:
        pnl = float(raw)
    except (TypeError, ValueError):
        return None
    return pnl - _num(fill.get("fee"), 0.0)


# --- FIFO pairing ----------------------------------------------------------

def fifo_pair(fills: list[dict]) -> tuple[list[dict], list[dict]]:
    """Pair closes to opens FIFO per coin.

    Returns ``(round_trips, closes)``:

    * ``round_trips`` — one record per matched lot portion:
      ``{coin, side, entry_px, entry_ts_ms, exit_px, exit_ts_ms,
      hold_s, matched_sz}``. ``side`` is +1 long / -1 short.
    * ``closes`` — one record per close fill: ``{coin, ts_ms,
      hold_s, sz, pnl_usd}`` where ``hold_s`` is the size-weighted
      hold of the lots that close matched and ``pnl_usd`` is the
      fill's own net PnL when present, else the FIFO-reconstructed
      PnL. Closes with no matching in-window open lot are skipped
      (their entry happened before the lookback, so the round trip
      cannot be copied).

    Approximation (documented in CALIBRATION.md): Hyperliquid fills
    do not carry a position id, so lots are paired purely by time
    order per coin. A wallet that flips a coin long->short without
    an intervening close, or that holds multiple same-coin lots,
    pairs oldest-first. This matches the scorer's FIFO profiler.
    """
    lots: dict[str, deque] = defaultdict(deque)
    round_trips: list[dict] = []
    closes: list[dict] = []
    for f in sorted(fills, key=fill_time_ms):
        coin = str(f.get("coin", "") or "")
        ts_ms = fill_time_ms(f)
        sz = fill_size(f)
        px = fill_price(f)
        if not coin or sz <= 0 or px <= 0 or ts_ms <= 0:
            continue
        if is_open(f):
            lots[coin].append(
                {"side": position_sign(f), "sz": sz, "px": px, "ts_ms": ts_ms}
            )
        elif is_close(f):
            side = position_sign(f)
            remaining = sz
            hold_w = 0.0
            matched = 0.0
            fifo_pnl = 0.0
            while remaining > 1e-12 and lots[coin]:
                lot = lots[coin][0]
                take = min(remaining, lot["sz"])
                fifo_pnl += (px - lot["px"]) * take * lot["side"]
                hold_w += (ts_ms - lot["ts_ms"]) / 1000.0 * take
                round_trips.append(
                    {
                        "coin": coin,
                        "side": lot["side"],
                        "entry_px": lot["px"],
                        "entry_ts_ms": lot["ts_ms"],
                        "exit_px": px,
                        "exit_ts_ms": ts_ms,
                        "hold_s": (ts_ms - lot["ts_ms"]) / 1000.0,
                        "matched_sz": take,
                    }
                )
                lot["sz"] -= take
                remaining -= take
                matched += take
                if lot["sz"] <= 1e-12:
                    lots[coin].popleft()
            if matched <= 0:
                # Close with no in-window open lot: entry predates the
                # lookback. Skip (cannot be copied, cannot hold-time it).
                continue
            pnl_field = fill_net_pnl(f)
            closes.append(
                {
                    "coin": coin,
                    "ts_ms": ts_ms,
                    "hold_s": hold_w / matched,
                    "sz": matched,
                    "pnl_usd": pnl_field if pnl_field is not None else fifo_pnl,
                }
            )
    return round_trips, closes


# --- Markouts --------------------------------------------------------------

class CandleLookup:
    """Close of the 1m candle containing a timestamp, per coin.

    ``candles`` maps coin -> iterable of (t_ms, close) with t_ms the
    candle start, sorted ascending. ``price_at_ms(coin, t_ms)``
    returns the close of the candle with start <= t_ms < start+60s,
    or None when no candle covers t_ms.
    """

    def __init__(self, candles: dict[str, list[tuple[int, float]]]):
        self._data: dict[str, tuple[list[int], list[float]]] = {}
        for coin, rows in candles.items():
            rows = sorted(rows)
            self._data[coin] = ([int(t) for t, _ in rows],
                                [float(c) for _, c in rows])

    def price_at_ms(self, coin: str, t_ms: int) -> float | None:
        entry = self._data.get(coin)
        if not entry:
            return None
        starts, closes = entry
        idx = bisect.bisect_right(starts, t_ms) - 1
        if idx < 0:
            return None
        if t_ms - starts[idx] >= 60_000:
            return None
        return closes[idx]


def signed_markout_bp(fill: dict, lookup: CandleLookup,
                      horizon_s: int) -> float | None:
    """Signed markout (bp) of one fill at ``horizon_s`` seconds."""
    sign = side_sign(fill)
    px = fill_price(fill)
    if sign == 0 or px <= 0:
        return None
    coin = str(fill.get("coin", "") or "")
    future = lookup.price_at_ms(coin, fill_time_ms(fill) + horizon_s * 1000)
    if future is None or future <= 0:
        return None
    return sign * (future - px) / px * 10_000.0


def notional_weighted_markouts(
    fills: list[dict], lookup: CandleLookup,
    horizons: tuple[int, ...] = MARKOUT_HORIZONS_S,
) -> dict:
    """Notional-weighted mean signed markout per horizon (bp).

    Also returns the fraction of total fill notional that had a
    markout at each horizon (coverage). Fills without a covering
    1m candle are excluded from that horizon's mean.
    """
    total_notional = sum(fill_notional(f) for f in fills)
    out: dict = {"total_notional": total_notional}
    for h in horizons:
        w_sum = 0.0
        m_sum = 0.0
        for f in fills:
            m = signed_markout_bp(f, lookup, h)
            if m is None:
                continue
            w = fill_notional(f)
            w_sum += w
            m_sum += w * m
        out[f"markout_{h}s_bp"] = (m_sum / w_sum) if w_sum > 0 else None
        out[f"markout_{h}s_coverage"] = (
            (w_sum / total_notional) if total_notional > 0 else 0.0
        )
    return out


# --- Drawdown --------------------------------------------------------------

def max_drawdown_pct(closes: list[dict]) -> float | None:
    """Worst peak-to-trough decline (%) of the cumulative net-PnL curve.

    Returns None when the cumulative curve never goes positive
    (no positive peak to measure a drawdown against) — the caller
    treats that as a failed gate, not a 0% drawdown.
    """
    if not closes:
        return None
    cum = 0.0
    peak = 0.0
    worst = 0.0
    for c in sorted(closes, key=lambda x: x["ts_ms"]):
        cum += c["pnl_usd"]
        if cum > peak:
            peak = cum
        if peak > 0:
            worst = max(worst, (peak - cum) / peak)
    if peak <= 0:
        return None
    return worst * 100.0


# --- Screening -------------------------------------------------------------

def screen_wallet(label: str, address: str, fills: list[dict],
                  lookup: CandleLookup, n_fetched: int = 0) -> dict:
    """Screen one wallet. Returns a metrics dict with ``eligible``.

    ``fills`` must already be filtered to the lookback window.
    ``n_fetched`` is the raw userFills count (2000 means the API cap
    truncated the wallet's history — coverage is then partial).
    """
    reasons: list[str] = []
    n_fills = len(fills)
    round_trips, closes = fifo_pair(fills)
    markouts = notional_weighted_markouts(fills, lookup)

    # Trade count.
    if n_fills < MIN_TRADES:
        reasons.append(f"only {n_fills} fills (< {MIN_TRADES})")

    # Markouts.
    m60 = markouts.get("markout_60s_bp")
    m600 = markouts.get("markout_600s_bp")
    cov60 = markouts.get("markout_60s_coverage", 0.0)
    cov600 = markouts.get("markout_600s_coverage", 0.0)
    min_cov = min(cov60, cov600)
    if min_cov < MIN_MARKOUT_COVERAGE:
        reasons.append(
            f"markout coverage {min_cov:.0%} (< {MIN_MARKOUT_COVERAGE:.0%})"
        )
    if m60 is None or m60 <= 0:
        reasons.append(f"60s markout {m60} bp (must be > 0)")
    if m600 is None or m600 <= 0:
        reasons.append(f"10min markout {m600} bp (must be > 0)")

    # Drawdown.
    cum_pnl = sum(c["pnl_usd"] for c in closes)
    dd = max_drawdown_pct(closes)
    if dd is None:
        reasons.append("no positive cumulative-PnL peak (DD undefined)")
    elif dd >= MAX_DRAWDOWN_PCT:
        reasons.append(f"max DD {dd:.1f}% (>= {MAX_DRAWDOWN_PCT:.0f}%)")

    # Median hold.
    median_hold_h: float | None = None
    if len(closes) < MIN_CLOSES:
        reasons.append(
            f"only {len(closes)} realized closes (< {MIN_CLOSES})"
        )
    else:
        median_hold_h = float(np.median([c["hold_s"] for c in closes])) / 3600.0
        if median_hold_h < MIN_MEDIAN_HOLD_H:
            reasons.append(
                f"median hold {median_hold_h:.2f}h (< {MIN_MEDIAN_HOLD_H}h)"
            )

    # Coin concentration.
    vol_by_coin: dict[str, float] = defaultdict(float)
    for f in fills:
        vol_by_coin[str(f.get("coin", "") or "")] += fill_notional(f)
    total_vol = sum(vol_by_coin.values())
    top_coin, top_vol = ("", 0.0)
    if vol_by_coin:
        top_coin, top_vol = max(vol_by_coin.items(), key=lambda kv: kv[1])
    top_share = (top_vol / total_vol) if total_vol > 0 else 0.0
    if top_share > MAX_COIN_SHARE:
        reasons.append(
            f"{top_coin} is {top_share:.0%} of volume (> {MAX_COIN_SHARE:.0%})"
        )

    # userFills cap truncation flag (informational, not a gate).
    truncated = n_fetched >= 2000
    earliest_ms = min((fill_time_ms(f) for f in fills), default=None)
    latest_ms = max((fill_time_ms(f) for f in fills), default=None)

    return {
        "label": label,
        "address": address,
        "eligible": not reasons,
        "reasons": reasons,
        "n_fetched": n_fetched,
        "n_fills": n_fills,
        "n_closes": len(closes),
        "n_round_trips": len(round_trips),
        "truncated_2000_cap": truncated,
        "earliest_ms": earliest_ms,
        "latest_ms": latest_ms,
        "markout_60s_bp": m60,
        "markout_600s_bp": m600,
        "markout_coverage": min_cov,
        "cum_net_pnl_usd": cum_pnl,
        "max_dd_pct": dd,
        "median_hold_h": median_hold_h,
        "top_coin": top_coin,
        "top_coin_share": top_share,
        "round_trips": round_trips,
    }
