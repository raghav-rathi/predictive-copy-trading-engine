"""Eligibility screening for the fade-the-loser paper book.

A wallet is fade-eligible iff BOTH gates hold over the 90-day window
2026-09-07 00:00 UTC -> 2026-12-06 14:00 UTC:

  (a) its notional-weighted markout is in the BOTTOM DECILE of the
      scored universe, and
  (b) its net PnL over the window is negative after fees.

Plus two feasibility floors: >= 50 fills in the window and median
round-trip hold >= 1h (fading sub-1h noise is uncopyable).

Dual-gate rationale (see README.md): a PnL-negative overtrader can
still be markout-positive -- good entries, terrible exits / overtrading
-- and fading THAT wallet loses money. Fading only wallets that are
both markout-negative AND PnL-negative selects for genuinely bad
entries, not just bad trade management.

Data: Hyperliquid info API, ``userFillsByTime`` (time-paged), which
returns the same fill objects as ``userFills`` but without the
2000-fill truncation: plain ``userFills`` returns at most the most
recent 2000 fills, which truncates high-frequency wallets (e.g.
winning-fortunes' most recent 2000 only reach back to 2026-09-22).
Time paging in 15-day chunks recovers the full window; any chunk that
still returns exactly 2000 fills is subdivided recursively, and the
run cross-checks the paged set against plain ``userFills``.

Markout horizon: the spec calls for a 60s markout from 1m candles,
but Hyperliquid serves 1m candles only ~3.5 days back (5000-bar cap;
verified 2026-12-06: earliest 1m bar 2026-12-03 02:19 UTC), so a
90-day 60s markout is not computable from this API today. The gate
therefore uses a 1h-bar-close markout proxy -- signed, notional
weighted, price = close of the 1h bar containing the fill (effective
horizon 0-60 min, mean ~30 min) -- built from the local 1h candle
cache, and the proxy is validated against true 60s markouts on the
recent window where 1m candles exist (see run_backtest.py and
CALIBRATION.md). The markout helper is horizon-agnostic: give it a
price-at-time function and it scores any horizon.
"""

import json
import time
import urllib.error
import urllib.request

import numpy as np

API_URL = "https://api.hyperliquid.xyz/info"

# 90-day screening window, UTC.
WINDOW_START_MS = 1788739200000  # 2026-09-07 00:00:00 UTC
WINDOW_END_MS = 1796565600000    # 2026-12-06 14:00:00 UTC

# Simulation window (subset of the screening window; see BACKTEST.md
# for the in-sample-screening caveat).
SIM_START_MS = 1794837600000  # 2026-11-16 14:00:00 UTC
SIM_END_MS = WINDOW_END_MS

# Eligibility floors.
MIN_TRADES = 50            # minimum fills in the 90-day window
MIN_MEDIAN_HOLD_MS = 3600 * 1000  # minimum median round-trip hold: 1h
MARKOUT_MIN_FILLS = 10     # minimum scored fills for a markout to count
DECILE = 0.10              # bottom-decile cutoff for gate (a)

# Coins with local 1h candle coverage (used for markouts + the book's
# fill-touch rule). Fills in other coins still count toward PnL, trade
# count and hold time, but cannot be markout-scored or faded.
CANDLE_COINS = ("BTC", "ETH", "HYPE")

# Wallet list copied verbatim from
# /home/hatch/workspace/copy-trading/paper_targets.json (read-only).
WALLETS = [
    ("Aaroh", "0x094833499583333b4294e61eb8efc20fcda97eb9"),
    ("GeorgV Copytrading", "0xa1222c3590709cd9bce80ae04c2fd07e89e8ab2a"),
    ("Queen [Bee]", "0x84054445bbc09d8cffc6e9c756b1c7d308e5039d"),
    ("Kairos Fi", "0xa2ec76b6464bcbd771f11b769d40055176a6e4a3"),
    ("AIQuantPulse", "0x8231fdf9997c003a267374b45fb25c0455aa1dcb"),
    ("V3 momentum", "0xd21fdb5f5e167c5a05aa6a544fa9afc313bb2454"),
    ("songer1993.hl", "0x3aa21f7f7d541454624bcea605ff5e704551cd00"),
    ("winning-fortunes", "0x00ae7dc3e9796260506afe8fdb0598c281f10776"),
    ("Apex Strategy", "0x817db4e64c444520c87e82484469a42cd47be38a"),
    ("pakhom", "0x2837c128734ade71c55085cbe556699f064ea4a4"),
    ("Aquila Chrysaetos", "0x50e2fe552727a4b8692c192b4f96d1a6b0d44394"),
    ("Vapor Vault", "0xa8a05f0c347eeece9b2581f33aa849ec8569a0ac"),
    ("Black Ops", "0x49a648936441b22f28f069d3c088928682b277ae"),
    ("Ultron", "0x45e7014f092c5f9c39482caec131346f13ac5e73"),
    ("69 Jump Street", "0xa844d7ac9fa3424c4fd38a25baa23e460ec3e802"),
]

# ---------------------------------------------------------------- HTTP ---


def post_info(payload, timeout=60, retries=3, sleep_s=0.5):
    """POST one JSON payload to the Hyperliquid info API with retries.

    Retries on 429 / RemoteDisconnected / URLError with linear
    backoff. Sleeps ``sleep_s`` between attempts only (callers own
    the polite inter-request sleep).
    """
    body = json.dumps(payload).encode()
    last_exc = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                API_URL, data=body, headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code == 429 and attempt < retries - 1:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError) as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise last_exc


# -------------------------------------------------------------- fills ---


def fetch_user_fills(user, sleep_s=0.5):
    """Plain ``userFills``: at most the most recent 2000 fills.

    Kept as a completeness cross-check for the time-paged fetch, not
    as the primary source (it truncates high-frequency wallets).
    """
    time.sleep(sleep_s)
    return post_info({"type": "userFills", "user": user})


def _fetch_fills_by_time(user, start_ms, end_ms, sleep_s):
    time.sleep(sleep_s)
    return post_info(
        {"type": "userFillsByTime", "user": user,
         "startTime": start_ms, "endTime": end_ms}
    )


def fetch_fills_paged(user, start_ms=WINDOW_START_MS, end_ms=WINDOW_END_MS,
                      chunk_days=15, sleep_s=0.5):
    """Fetch every fill for ``user`` in [start_ms, end_ms) via
    ``userFillsByTime`` in ``chunk_days``-day chunks.

    Returns ``(fills, meta)`` where fills are sorted ascending by
    time, deduplicated by ``tid``, and meta records chunk counts and
    any subdivision (a chunk returning exactly 2000 fills is split in
    half and re-fetched, so the 2000-fill cap can never silently
    truncate the window).
    """
    meta = {"chunks": 0, "subdivisions": 0, "truncated_chunks": []}
    seen = {}
    chunk_ms = chunk_days * 24 * 3600 * 1000

    def _fetch_range(lo, hi):
        fills = _fetch_fills_by_time(user, lo, hi, sleep_s)
        meta["chunks"] += 1
        if len(fills) >= 2000 and hi - lo > 3600 * 1000:
            # Suspicious: may have hit the cap. Subdivide and re-fetch.
            meta["subdivisions"] += 1
            mid = (lo + hi) // 2
            _fetch_range(lo, mid)
            _fetch_range(mid, hi)
            return
        if len(fills) >= 2000:
            meta["truncated_chunks"].append((lo, hi, len(fills)))
        for f in fills:
            seen[f.get("tid", (f["coin"], f["time"], f["px"], f["sz"]))] = f

    lo = start_ms
    while lo < end_ms:
        hi = min(lo + chunk_ms, end_ms)
        _fetch_range(lo, hi)
        lo = hi

    fills = sorted(seen.values(), key=lambda f: f["time"])
    return fills, meta


def fetch_1m_candles(coin, start_ms, end_ms, sleep_s=0.5):
    """Fetch 1m candles for ``coin`` over [start_ms, end_ms).

    Chunked to 3 days per request (4320 bars, under the 5000-bar
    cap). NOTE: Hyperliquid serves 1m candles only ~3.5 days back;
    older ranges return []. Callers must handle an empty result.
    Returns a list of candle dicts sorted ascending by ``t``.
    """
    out = []
    chunk_ms = 3 * 24 * 3600 * 1000
    lo = start_ms
    while lo < end_ms:
        hi = min(lo + chunk_ms, end_ms)
        time.sleep(sleep_s)
        out.extend(post_info({"type": "candleSnapshot", "req": {
            "coin": coin, "interval": "1m",
            "startTime": lo, "endTime": hi}}))
        lo = hi
    out.sort(key=lambda c: c["t"])
    return out


# ------------------------------------------------------------- fills ---


def parse_fill(f):
    """Normalise one raw fill dict.

    side "A" = taker bought (crossed the ask), "B" = taker sold.
    ``signed`` is +1 for a buy, -1 for a sell; ``sz`` is always
    positive. ``closedPnl`` / ``fee`` are per-fill realised PnL and
    fee in USDC.
    """
    return {
        "coin": f["coin"],
        "px": float(f["px"]),
        "sz": float(f["sz"]),
        "side": f["side"],
        "signed": 1 if f["side"] == "A" else -1,
        "time": int(f["time"]),
        "dir": f.get("dir"),
        "closedPnl": float(f.get("closedPnl") or 0.0),
        "fee": float(f.get("fee") or 0.0),
        "startPosition": float(f.get("startPosition") or 0.0),
        "tid": f.get("tid"),
    }


def wallet_pnl(fills):
    """Net PnL after fees over the given (parsed) fills.

    Returns dict with net, gross closed PnL, fees, n fills.
    ``closedPnl`` is realised PnL booked on close fills; summing it
    over all fills plus subtracting all fees gives window net PnL
    (open positions' unrealised PnL is excluded -- it is not booked).
    """
    gross = sum(f["closedPnl"] for f in fills)
    fees = sum(f["fee"] for f in fills)
    return {"net": gross - fees, "gross_closed_pnl": gross,
            "fees": fees, "n_fills": len(fills)}


def fifo_round_trips(fills):
    """Match opens to closes FIFO per coin; return closed lots.

    Each lot: open/close time, coin, signed size, open/close px,
    hold_ms. A fill is decomposed against the running position:
    same-direction size opens a lot, opposite-direction size closes
    the oldest open lots. Partial closes consume lots FIFO.
    """
    lots = []          # closed lots
    open_lots = {}     # coin -> list of [time, px, signed_sz]
    position = {}      # coin -> signed size
    for f in fills:
        coin = f["coin"]
        delta = f["signed"] * f["sz"]
        pos = position.get(coin, 0.0)
        queue = open_lots.setdefault(coin, [])
        remaining = delta
        if pos != 0.0 and (pos > 0) != (delta > 0):
            # Opposite direction: close oldest lots first.
            close_sz = min(abs(delta), abs(pos))
            need = close_sz
            while need > 1e-12 and queue:
                ot, opx, osz = queue[0]
                take = min(abs(osz), need)
                lots.append({
                    "coin": coin, "open_time": ot, "close_time": f["time"],
                    "open_px": opx, "close_px": f["px"],
                    "sz": take, "signed": 1 if osz > 0 else -1,
                    "hold_ms": f["time"] - ot,
                })
                if abs(osz) <= take + 1e-12:
                    queue.pop(0)
                else:
                    queue[0][2] = osz - take * (1 if osz > 0 else -1)
                need -= take
            remaining = delta - close_sz * (1 if delta > 0 else -1)
            # remaining has the sign of delta and is an open (flip).
        if abs(remaining) > 1e-12:
            queue.append([f["time"], f["px"], remaining])
        # Position is exactly the sum of the open lots.
        position[coin] = sum(l[2] for l in queue)
    return lots


def median_hold_ms(fills):
    """Median round-trip hold (ms) over FIFO-matched closed lots.

    Returns None when the wallet closed no round trip in the window.
    """
    lots = fifo_round_trips(fills)
    if not lots:
        return None
    return float(np.median([lot["hold_ms"] for lot in lots]))


# ----------------------------------------------------------- markout ---


def bottom_decile_threshold(values):
    """10th-percentile cutoff (linear interpolation) of a list of
    markouts. Wallets at or below the cutoff pass gate (a)."""
    if not values:
        return None
    return float(np.percentile(np.asarray(values, dtype=float), DECILE * 100))


class BarClosePriceIndex:
    """Price-at-time from local 1h candles: price(t) = close of the
    1h bar containing t. Effective horizon 0-60 min, mean ~30 min.
    This is the markout price source (see module docstring for why
    the 60s / 1m source is unavailable over 90 days).
    """

    def __init__(self, candles_by_coin):
        """candles_by_coin: {coin: DataFrame with ms index, 'c'}."""
        self._closes = {}
        for coin, df in candles_by_coin.items():
            idx = np.asarray(df.index.values, dtype=np.int64)
            closes = np.asarray(df["c"].values, dtype=float)
            order = np.argsort(idx)
            self._closes[coin] = (idx[order], closes[order])

    def price_at(self, coin, t_ms):
        """Close of the 1h bar containing t_ms, or None if the coin
        has no candle coverage at t_ms."""
        pair = self._closes.get(coin)
        if pair is None:
            return None
        idx, closes = pair
        i = np.searchsorted(idx, t_ms, side="right") - 1
        if i < 0 or idx[i] + 3600 * 1000 <= t_ms:
            return None
        return float(closes[i])


class MinutePriceIndex:
    """True 60s price source from 1m candles: price(t) = open of the
    1m bar starting at the first minute boundary >= t. Used only to
    validate the 1h-bar-close proxy on the recent window where 1m
    candles exist."""

    def __init__(self, candles_by_coin):
        self._opens = {}
        for coin, candles in candles_by_coin.items():
            ts = np.asarray([c["t"] for c in candles], dtype=np.int64)
            opens = np.asarray([float(c["o"]) for c in candles], dtype=float)
            order = np.argsort(ts)
            self._opens[coin] = (ts[order], opens[order])

    def price_at(self, coin, t_ms):
        pair = self._opens.get(coin)
        if pair is None:
            return None
        ts, opens = pair
        i = np.searchsorted(ts, t_ms, side="left")
        if i >= len(ts):
            return None
        return float(opens[i])


def wallet_markout(fills, price_index, horizon_ms=60_000):
    """Notional-weighted signed markout over (parsed) fills.

    markout(fill) = signed * (price(t + horizon) - px) / px, where
    price() comes from ``price_index`` (1h-bar-close proxy by
    default; pass a MinutePriceIndex with horizon 60_000 for the true
    60s markout). Weighted by fill notional (px * sz). Fills in coins
    without price coverage are skipped and counted.

    Returns dict: markout (None if < MARKOUT_MIN_FILLS scored),
    n_scored, n_skipped, notional.
    """
    num = 0.0
    den = 0.0
    n_scored = 0
    n_skipped = 0
    for f in fills:
        px60 = price_index.price_at(f["coin"], f["time"] + horizon_ms)
        if px60 is None:
            n_skipped += 1
            continue
        notional = f["px"] * f["sz"]
        m = f["signed"] * (px60 - f["px"]) / f["px"]
        num += notional * m
        den += notional
        n_scored += 1
    markout = (num / den) if (den > 0 and n_scored >= MARKOUT_MIN_FILLS) else None
    return {"markout": markout, "n_scored": n_scored,
            "n_skipped": n_skipped, "notional": den}


# ---------------------------------------------------------- screening ---


def screen_wallet(label, fills, price_index, threshold):
    """Apply the dual gate + feasibility floors to one wallet.

    ``threshold`` is the bottom-decile markout cutoff (None until the
    universe is scored; pass None to compute the wallet's components
    without the gate-(a) verdict).
    Returns a row dict with every component and the verdicts.
    """
    pnl = wallet_pnl(fills)
    mk = wallet_markout(fills, price_index)
    med_hold = median_hold_ms(fills)
    n = len(fills)
    gate_a = (mk["markout"] is not None and threshold is not None
              and mk["markout"] <= threshold)
    gate_b = pnl["net"] < 0
    floors = (n >= MIN_TRADES
              and med_hold is not None and med_hold >= MIN_MEDIAN_HOLD_MS)
    return {
        "label": label,
        "n_fills": n,
        "markout": mk["markout"],
        "markout_n_scored": mk["n_scored"],
        "markout_n_skipped": mk["n_skipped"],
        "gate_a_bottom_decile": gate_a,
        "net_pnl": pnl["net"],
        "gross_closed_pnl": pnl["gross_closed_pnl"],
        "fees": pnl["fees"],
        "gate_b_pnl_negative": gate_b,
        "median_hold_ms": med_hold,
        "floors_pass": floors,
        "eligible": gate_a and gate_b and floors,
    }


def screen_universe(rows):
    """Second pass: compute the bottom-decile threshold over the
    scored wallets and fill in gate (a) + eligibility for each row
    (rows as returned by screen_wallet with threshold=None)."""
    scored = [r["markout"] for r in rows if r["markout"] is not None]
    threshold = bottom_decile_threshold(scored)
    for r in rows:
        r["gate_a_bottom_decile"] = (
            r["markout"] is not None and threshold is not None
            and r["markout"] <= threshold)
        r["eligible"] = (r["gate_a_bottom_decile"]
                         and r["gate_b_pnl_negative"] and r["floors_pass"])
    return rows, threshold
