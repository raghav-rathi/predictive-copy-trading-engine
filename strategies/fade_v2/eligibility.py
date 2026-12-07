"""Eligibility screening for the fade_v2 paper book (batch 58).

Advances ledger experiment #4 (fade-the-loser). Batch 57's
``fade_loser_book`` FAILED with no book: 0/15 wallets passed the dual
gate, and its 1h-bar-close markout proxy FAILED validation against
true 60s markouts (Spearman -0.15), so gate (a) there was a
1h-horizon gate, not a 60s gate.

Changes in this unit:

* EXPANDED universe: the 15 public vault leaders (verbatim from
  ``paper_targets.json``) PLUS the 40 worst 30-day-PnL wallets from
  the public Hyperliquid leaderboard dump
  (``https://stats-data.hyperliquid.xyz/Mainnet/leaderboard``,
  a static JSON file -- there is NO ``{"type": "leaderboard"}``
  info-API endpoint; posting that returns HTTP 422), filtered to
  month volume $50k-$20M and account value >= $100 so the fill
  fetch stays feasible. Target: >= 50 wallets screened.
* Markouts from PAGED 5m candles (10min primary horizon, 15min as a
  robustness check) -- NO 1h-bar-close proxy anywhere in this unit.
  The 5m history the public API serves is capped at the most recent
  5,000 bars (~17.4 days; verified 2026-12-07: earliest 5m bar
  2026-11-20 05:25 UTC, and a request for Sep 2026 returns []), so
  gate (a) is computed over the 5m-available window only
  (2026-11-20 03:05 -> 2026-12-07 14:00 UTC), while gate (b) net
  PnL still covers the full 90-day window. That split is forced by
  the API, not a choice, and is recorded in every output.
* **Fill-sign convention CORRECTED (see CALIBRATION.md).**
  ``fade_loser_book.parse_fill`` derives a fill's sign from
  ``side`` ("A" = buy). That is backwards: replaying all 384k
  fetched fills against each fill's exchange-reported
  ``startPosition`` shows side-based signs reproduce the position
  on only 95 of 81,407 BTC/ETH/HYPE fills, while ``dir``-based
  signs reproduce it on 81,355 (the 52 residuals are
  same-millisecond ordering ties). The joint distribution is
  total: side "A" pairs ONLY with sell-side dirs ("Close Long",
  "Open Short", "Sell") and side "B" ONLY with buy-side dirs
  ("Open Long", "Close Short", "Buy"). This unit therefore signs
  fills from ``dir`` (side only as a fallback, with the corrected
  A = sell / B = buy mapping). Batch 57's screening, markouts and
  (unrun) book all used the backwards convention -- its markouts
  are negated and its gate-A verdicts do not stand as computed.
  The book is copied-and-adapted (not imported) for this reason.
* The dual gate itself is UNCHANGED in spirit: fade ONLY wallets
  that are BOTH bottom-decile markout AND net-PnL-negative over the
  window, plus the >= 50 fills and median-hold >= 1h floors.

Reuse: fill fetching / PnL / FIFO round trips / markout scoring /
gate helpers are imported from ``strategies.fade_loser_book`` where
they are horizon- and window-agnostic. The fill fetch here is a
budgeted variant (per-wallet call cap) because leaderboard wallets
can be far more active than the 15 vaults; a wallet that blows the
budget is recorded attempted-but-unusable, never silently partial.

Window (UTC): screening 2026-09-08 14:00 -> 2026-12-07 14:00;
simulation 2026-11-17 14:00 -> 2026-12-07 14:00.
"""

import json
import time
import urllib.error
import urllib.request

import numpy as np

from strategies.fade_loser_book import eligibility as flb

# 90-day screening window, UTC.
WINDOW_START_MS = 1788876000000  # 2026-09-08 14:00:00 UTC
WINDOW_END_MS = 1796652000000    # 2026-12-07 14:00:00 UTC

# Simulation window (subset of the screening window; same in-sample
# caveat as batch 57 -- see BACKTEST.md).
SIM_START_MS = 1794924000000  # 2026-11-17 14:00:00 UTC
SIM_END_MS = WINDOW_END_MS

# Eligibility floors (unchanged from batch 57).
MIN_TRADES = 50            # minimum fills in the 90-day window
MIN_MEDIAN_HOLD_MS = 3600 * 1000  # minimum median round-trip hold: 1h
MARKOUT_MIN_FILLS = 10     # minimum scored fills for a markout to count
DECILE = 0.10              # bottom-decile cutoff for gate (a)

# Coins with candle coverage (markouts + the book's fill-touch rule).
CANDLE_COINS = ("BTC", "ETH", "HYPE")

# The 15 public vault leaders, verbatim from
# /home/hatch/workspace/copy-trading/paper_targets.json (read-only).
VAULT_WALLETS = list(flb.WALLETS)

# Leaderboard discovery (public static dump, NOT the info API).
LEADERBOARD_URL = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"
LB_N = 40                     # leaderboard wallets to add
LB_MIN_MONTH_VLM = 50_000      # month volume floor (USD)
LB_MAX_MONTH_VLM = 20_000_000  # month volume ceiling (fetch feasibility)
LB_MIN_ACCOUNT_VALUE = 100     # account-value floor (USD)

# Markout horizons from 5m candles. Primary 10min; 15min is the
# robustness check. Effective horizons are quantised by the 5m grid:
# price(t + 10min) is the open of the first 5m bar starting at or
# after t + 10min, i.e. a 10-15min horizon (mean ~12.5min); 15min
# likewise means 15-20min (mean ~17.5min).
MARKOUT_HORIZON_MS = 600_000    # 10min (primary gate horizon)
MARKOUT_HORIZON_15M_MS = 900_000  # 15min (robustness)

# Fill-fetch budget: leaderboard wallets can be hyperactive; a
# wallet that needs more calls than this is recorded unusable
# (budget_exceeded) instead of stalling the run.
FETCH_CHUNK_DAYS = 30
FETCH_MAX_CALLS_PER_WALLET = 120


# ------------------------------------------------------- leaderboard ---


def get_json(url, timeout=120, retries=3):
    """GET a JSON document with retries on transient failures."""
    last_exc = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except (urllib.error.URLError, ConnectionError, TimeoutError) as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise last_exc


def fetch_leaderboard(url=LEADERBOARD_URL):
    """Download the public leaderboard dump; return its rows."""
    data = get_json(url)
    rows = data.get("leaderboardRows") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError("unexpected leaderboard shape: "
                         f"{type(data).__name__}")
    return rows


def _window_perf(row, window):
    """One window's {pnl, roi, vlm} dict (values are strings)."""
    for name, perf in row.get("windowPerformances") or []:
        if name == window:
            return perf or {}
    return {}


def _fnum(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def select_leaderboard_wallets(rows, exclude_addresses=(), n=LB_N,
                               min_vlm=LB_MIN_MONTH_VLM,
                               max_vlm=LB_MAX_MONTH_VLM,
                               min_account_value=LB_MIN_ACCOUNT_VALUE):
    """Pick the ``n`` worst month-PnL leaderboard wallets.

    Filters: month volume in [min_vlm, max_vlm], account value >=
    min_account_value, address not in ``exclude_addresses``.
    Discovery only -- the dual gate is computed from fills later,
    never from leaderboard PnL (leaderboard PnL is not perp-only
    and rewards leverage/luck; see the ledger's failure taxonomy).
    Returns a list of dicts {label, address, month_pnl, month_vlm,
    account_value}, worst month PnL first.
    """
    excluded = {a.lower() for a in exclude_addresses}
    cands = []
    for row in rows:
        address = row.get("ethAddress") or ""
        if not address or address.lower() in excluded:
            continue
        month = _window_perf(row, "month")
        pnl = _fnum(month.get("pnl"))
        vlm = _fnum(month.get("vlm"))
        av = _fnum(row.get("accountValue"))
        if not (min_vlm <= vlm <= max_vlm):
            continue
        if av < min_account_value:
            continue
        name = row.get("displayName")
        label = name if name else "LB-" + address[:10]
        cands.append({"label": label, "address": address,
                      "month_pnl": pnl, "month_vlm": vlm,
                      "account_value": av})
    cands.sort(key=lambda c: c["month_pnl"])
    return cands[:n]


# ------------------------------------------------------------ candles ---
# ------------------------------------------------------- fill signing ---


# Direction of the wallet's POSITION CHANGE per fill, from the
# fill's ``dir`` field. Verified against the exchange-reported
# ``startPosition`` on all 384k fetched fills: dir-based signs
# reproduce the running position on 81,355/81,407 BTC/ETH/HYPE
# fills (52 residuals are same-millisecond ordering ties), while
# the side-based convention (``fade_loser_book.parse_fill``: "A" =
# buy) reproduces it on only 95. The joint distribution is total:
# side "A" pairs ONLY with sell-side dirs ("Close Long",
# "Open Short", "Sell") and side "B" ONLY with buy-side dirs
# ("Open Long", "Close Short", "Buy") -- i.e. in this endpoint
# side "A" is the ASK side (the user sold) and "B" the BID side
# (the user bought), the opposite of the batch-57 assumption.
# "Long > Short" / "Short > Long" are flip fills: the position
# change is the full signed size (-sz / +sz). "Settlement" and
# "Spot Dust Conversion" carry no position direction; they fall
# back to the (corrected) side mapping.
DIR_SIGN = {
    "Open Long": 1,
    "Close Short": 1,
    "Buy": 1,
    "Short > Long": 1,
    "Open Short": -1,
    "Close Long": -1,
    "Sell": -1,
    "Long > Short": -1,
}


def fill_signed(f):
    """Signed direction (+1 buy / -1 sell) of one raw fill.

    From ``dir`` when it is a recognised position-change direction;
    otherwise from ``side`` with the CORRECTED mapping (A = sell,
    B = buy -- the reverse of ``fade_loser_book.parse_fill``).
    """
    sign = DIR_SIGN.get(f.get("dir"))
    if sign is not None:
        return sign
    return -1 if f.get("side") == "A" else 1


def parse_fill_dir(f):
    """Normalise one raw fill dict, signing it from ``dir``.

    Same shape as ``fade_loser_book.parse_fill`` except ``signed``
    comes from :func:`fill_signed`, not from ``side``. All other
    fields are identical, so screening / markout / FIFO helpers
    from ``fade_loser_book`` work unchanged on the output.
    """
    parsed = flb.parse_fill(f)
    parsed["signed"] = fill_signed(f)
    return parsed


# ------------------------------------------------------------ candles ---


def fetch_5m_candles(coin, start_ms, end_ms, sleep_s=0.5):
    """Fetch 5m candles for ``coin`` over [start_ms, end_ms).

    Pages BACKWARDS with endTime: each ``candleSnapshot`` call
    returns at most the most recent 5,000 bars in the requested
    range, so request [end - 5000 bars, end), then move ``end`` to
    the first returned bar's time and repeat. Returns bars sorted
    ascending by ``t``, deduplicated. NOTE: the public API serves
    only ~17.4 days of 5m history (verified 2026-12-07); ranges
    older than that return [] and the loop ends -- callers must use
    the returned first-bar time as the real markout-window start.
    """
    out = []
    seen = set()
    end = end_ms
    while end > start_ms:
        lo = max(start_ms, end - 5000 * 300000)
        time.sleep(sleep_s)
        bars = flb.post_info({"type": "candleSnapshot", "req": {
            "coin": coin, "interval": "5m",
            "startTime": lo, "endTime": end}})
        if not bars:
            break
        first_t = None
        for b in bars:
            t = int(b["t"])
            if t not in seen:
                seen.add(t)
                out.append(b)
            if first_t is None or t < first_t:
                first_t = t
        if first_t is None or first_t >= end:
            break  # no progress: at the history floor
        end = first_t
    out.sort(key=lambda c: c["t"])
    return out


class FiveMinutePriceIndex(flb.MinutePriceIndex):
    """Price-at-time from 5m candles.

    price(t) = open of the first 5m bar starting at or after t, so
    a markout at horizon h reads the price h to h+5min after the
    fill (mean h+2.5min). Inherits the minute-index mechanics
    (``t``/``o`` candle dicts, searchsorted lookup); the name marks
    the 5m quantisation so nobody mistakes it for a 1m source.
    """


# --------------------------------------------------------------- fills ---


def fetch_fills_paged_budgeted(user, start_ms=WINDOW_START_MS,
                               end_ms=WINDOW_END_MS, chunk_days=30,
                               sleep_s=0.5,
                               max_calls=FETCH_MAX_CALLS_PER_WALLET):
    """Time-paged ``userFillsByTime`` fetch with a call budget.

    Same semantics as ``fade_loser_book.fetch_fills_paged`` (chunked
    ranges, recursive subdivision of any chunk returning exactly
    2,000 fills, dedup by tid, ascending time order) plus
    ``meta["calls"]`` and ``meta["budget_exceeded"]``: when the call
    budget is hit mid-fetch the partial fill list is returned with
    ``budget_exceeded=True`` so the caller can record the wallet as
    attempted-but-unusable instead of screening a truncated window.
    """
    meta = {"chunks": 0, "subdivisions": 0, "truncated_chunks": [],
            "calls": 0, "budget_exceeded": False}
    seen = {}
    chunk_ms = chunk_days * 24 * 3600 * 1000

    def _fetch_range(lo, hi):
        if meta["calls"] >= max_calls:
            meta["budget_exceeded"] = True
            return
        time.sleep(sleep_s)
        fills = flb.post_info(
            {"type": "userFillsByTime", "user": user,
             "startTime": lo, "endTime": hi})
        meta["calls"] += 1
        meta["chunks"] += 1
        if len(fills) >= 2000 and hi - lo > 3600 * 1000:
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
    while lo < end_ms and not meta["budget_exceeded"]:
        hi = min(lo + chunk_ms, end_ms)
        _fetch_range(lo, hi)
        lo = hi

    fills = sorted(seen.values(), key=lambda f: f["time"])
    return fills, meta


# ----------------------------------------------------------- screening ---


def screen_wallet_5m(label, parsed_fills, price_index_5m, threshold,
                     markout_start_ms,
                     horizon_ms=MARKOUT_HORIZON_MS):
    """Apply the dual gate + floors to one wallet, 5m markouts.

    ``parsed_fills`` are the wallet's fills over the full 90-day
    window (PnL, trade count, median hold all use these).
    Markout (gate a) is computed ONLY on fills at or after
    ``markout_start_ms`` (the first available 5m bar) in
    BTC/ETH/HYPE, at ``horizon_ms`` from the 5m price index.
    ``threshold`` is the bottom-decile cutoff (None on the first
    pass; see ``screen_universe``). Returns a row dict with the
    same keys as ``fade_loser_book.screen_wallet`` plus the 5m
    markout window/horizon and the markout fill count.
    """
    pnl = flb.wallet_pnl(parsed_fills)
    mk_fills = [f for f in parsed_fills
                if f["time"] >= markout_start_ms
                and f["coin"] in CANDLE_COINS]
    mk = flb.wallet_markout(mk_fills, price_index_5m,
                            horizon_ms=horizon_ms)
    med_hold = flb.median_hold_ms(parsed_fills)
    n = len(parsed_fills)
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
        "markout_n_in_window": len(mk_fills),
        "markout_window_start_ms": markout_start_ms,
        "markout_horizon_ms": horizon_ms,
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
    """Second pass over ``screen_wallet_5m`` rows (threshold=None):
    compute the bottom-decile markout cutoff over scored wallets
    and fill in gate (a) + eligibility. Delegates to the batch-57
    implementation (same row shape)."""
    return flb.screen_universe(rows)


def spearman_rho(xs, ys):
    """Spearman rank correlation of two equal-length sequences.

    Ranks with average-tie handling, then Pearson on the ranks.
    Pure numpy (no scipy dependency). Returns None when fewer than
    3 paired values are given or either side is constant.
    """
    xs = np.asarray(xs, dtype=float)
    ys = np.asarray(ys, dtype=float)
    if len(xs) != len(ys) or len(xs) < 3:
        return None

    def _ranks(v):
        order = np.argsort(v, kind="stable")
        ranks = np.empty(len(v), dtype=float)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            ranks[order[i:j + 1]] = (i + j) / 2.0
            i = j + 1
        return ranks

    rx, ry = _ranks(xs), _ranks(ys)
    if np.std(rx) == 0.0 or np.std(ry) == 0.0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])
