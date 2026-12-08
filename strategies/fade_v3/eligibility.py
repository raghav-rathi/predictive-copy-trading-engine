"""Eligibility screening for the fade_v3 paper book (batch 59).

Advances ledger experiment #4 (fade-the-loser). Batch 58's ``fade_v2``
technically passed its gate (+$2,727.13, PF 2.27) but the print was
carried by ONE wallet (LB-0xaac091f5 +$4,090.81; ex-it the book is
-$1,363.68), it ended with 220 open fade lots and NO open-lot cap,
and its 90-day screen OVERLAPPED its 20-day sim window (the
in-sample caveat in its BACKTEST.md). This unit fixes all three:

* NON-OVERLAPPING windows. The 90-day screen ENDS exactly when the
  20-day sim window STARTS:
  screen 2026-08-20 14:00 -> 2026-11-18 14:00 UTC,
  sim    2026-11-18 14:00 -> 2026-12-08 14:00 UTC.
  No fill, price, or screening input comes from the sim window.
* Open-lot caps (see ``book.py``): at most 50 open fade lots
  book-wide, and no single wallet may contribute more than 25% of
  faded trades; the ex-top-wallet net is reported next to the
  headline net and is part of the gate.
* The dual gate itself is UNCHANGED: bottom-decile markout AND
  net-PnL-negative over the 90-day screen, plus the >= 50 fills and
  median-hold >= 1h floors. Half size ($500/trade), maker fees
  (0.015%/side).

ONE forced change vs fade_v2: the markout horizon moves 10min -> 15min
and the price grid moves 5m -> 15m candles. Verified live 2026-12-08:
a 5m ``candleSnapshot`` over the screen window returns [] -- the API
serves only the most recent ~5,000 5m bars (~17.4 days), so the
earliest 5m bar is ~2026-11-21, INSIDE the sim window; scoring the
screen with 5m candles would reintroduce the overlap this unit
exists to remove. 15m candles reach back ~52 days (5,000 x 15min):
the first 15m bar in the screen window is 2026-10-17 11:15 UTC, so
gate (a) is a ~32-day 15min markout (effective horizon 15-30min,
mean ~22.5min) over the tail of the screen, gate (b) a 90-day PnL.
The 30min horizon (15m grid, effective 30-45min) is the robustness
check. The 15m markouts are validated against 5m-derived markouts
at the same 15min horizon on sim-window fills where both grids
exist (see ``run_backtest.py``) -- a measurement check that does
not feed the gate.

Fill signing is unchanged from fade_v2 and is re-exported here:
signs come from ``dir`` first (side "A" is the ASK side -- the user
sold -- proven by the 383,998-fill ``startPosition`` replay in
batch 58; see CALIBRATION.md). The book's sign-fill regression test
lives in ``test_fade_v3.py``.
"""

import time

from strategies.fade_loser_book import eligibility as flb
from strategies.fade_v2 import eligibility as elig2

# Re-exported from fade_v2 (same convention, same evidence).
DIR_SIGN = elig2.DIR_SIGN
fill_signed = elig2.fill_signed
parse_fill_dir = elig2.parse_fill_dir
spearman_rho = elig2.spearman_rho
fetch_fills_paged_budgeted = elig2.fetch_fills_paged_budgeted
fetch_5m_candles = elig2.fetch_5m_candles

# NON-OVERLAPPING windows, UTC. Verified with `date -d`:
#   2026-08-20 14:00 = 1787234400, 2026-11-18 14:00 = 1795010400,
#   2026-12-08 14:00 = 1796738400.
#   Screen is exactly 90 days: 1795010400 - 90*86400 = 1787234400.
SCREEN_START_MS = 1787234400000  # 2026-08-20 14:00:00 UTC
SCREEN_END_MS = 1795010400000    # 2026-11-18 14:00:00 UTC
SIM_START_MS = SCREEN_END_MS     # screen ends exactly at sim start
SIM_END_MS = 1796738400000       # 2026-12-08 14:00:00 UTC

# Eligibility floors (unchanged from batch 57/58).
MIN_TRADES = 50            # minimum fills in the 90-day window
MIN_MEDIAN_HOLD_MS = 3600 * 1000  # minimum median round-trip hold: 1h
MARKOUT_MIN_FILLS = 10     # minimum scored fills for a markout to count
DECILE = 0.10              # bottom-decile cutoff for gate (a)

# Coins with candle coverage (markouts + the book's fill-touch rule).
CANDLE_COINS = ("BTC", "ETH", "HYPE")

# Markout horizons from 15m candles. Primary 15min; 30min is the
# robustness check. Effective horizons are quantised by the 15m grid:
# price(t + 15min) is the open of the first 15m bar starting at or
# after t + 15min, i.e. a 15-30min horizon (mean ~22.5min); 30min
# likewise means 30-45min (mean ~37.5min).
MARKOUT_HORIZON_MS = 900_000     # 15min (primary gate horizon)
MARKOUT_HORIZON_30M_MS = 1_800_000  # 30min (robustness)

# Fill-fetch budget (same as fade_v2: leaderboard wallets can be
# hyperactive; a wallet that blows the budget is recorded
# attempted-but-unusable, never silently partial).
FETCH_CHUNK_DAYS = 30
FETCH_MAX_CALLS_PER_WALLET = 120

# 15m candles are fetched a little past the screen end so the
# markouts of the last screen fills (which look 15-30min forward)
# can be scored. These are market prices, not sim fills; the gate
# never sees a sim-window fill.
CANDLE_FETCH_PAD_MS = 48 * 3600 * 1000  # 48h past the screen end


# ------------------------------------------------------------ candles ---


def fetch_15m_candles(coin, start_ms, end_ms, sleep_s=0.5):
    """Fetch 15m candles for ``coin`` over [start_ms, end_ms).

    Pages BACKWARDS with endTime: each ``candleSnapshot`` call
    returns at most the most recent 5,000 bars in the requested
    range, so request [end - 5000 bars, end), then move ``end`` to
    the first returned bar's time and repeat. Returns bars sorted
    ascending by ``t``, deduplicated. NOTE: the public API serves
    only ~52 days of 15m history (verified 2026-12-08: earliest
    15m bar 2026-10-17 11:15 UTC for a request starting 2026-08-20);
    ranges older than that return [] and the loop ends -- callers
    must use the returned first-bar time as the real markout-window
    start. Same mechanics as ``fade_v2.fetch_5m_candles`` with a
    900_000 ms bar.
    """
    out = []
    seen = set()
    end = end_ms
    while end > start_ms:
        lo = max(start_ms, end - 5000 * 900000)
        time.sleep(sleep_s)
        bars = flb.post_info({"type": "candleSnapshot", "req": {
            "coin": coin, "interval": "15m",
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


class FifteenMinutePriceIndex(flb.MinutePriceIndex):
    """Price-at-time from 15m candles.

    price(t) = open of the first 15m bar starting at or after t, so
    a markout at horizon h reads the price h to h+15min after the
    fill (mean h+7.5min). Inherits the minute-index mechanics
    (``t``/``o`` candle dicts, searchsorted lookup); the name marks
    the 15m quantisation so nobody mistakes it for a 5m or 1m source.
    """


# ----------------------------------------------------------- screening ---


def screen_wallet_15m(label, parsed_fills, price_index_15m, threshold,
                      markout_start_ms,
                      horizon_ms=MARKOUT_HORIZON_MS):
    """Apply the dual gate + floors to one wallet, 15m markouts.

    ``parsed_fills`` are the wallet's fills over the full 90-day
    screen window (PnL, trade count, median hold all use these).
    Markout (gate a) is computed ONLY on fills at or after
    ``markout_start_ms`` (the first available 15m bar) in
    BTC/ETH/HYPE, at ``horizon_ms`` from the 15m price index.
    ``threshold`` is the bottom-decile cutoff (None on the first
    pass; see ``screen_universe``). Returns a row dict with the
    same keys as ``fade_v2.screen_wallet_5m`` plus the 15m
    markout window/horizon and the markout fill count.
    """
    pnl = flb.wallet_pnl(parsed_fills)
    mk_fills = [f for f in parsed_fills
                if f["time"] >= markout_start_ms
                and f["coin"] in CANDLE_COINS]
    mk = flb.wallet_markout(mk_fills, price_index_15m,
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
    """Second pass over ``screen_wallet_15m`` rows (threshold=None):
    compute the bottom-decile markout cutoff over scored wallets
    and fill in gate (a) + eligibility. Delegates to the batch-57
    implementation (same row shape)."""
    return flb.screen_universe(rows)
