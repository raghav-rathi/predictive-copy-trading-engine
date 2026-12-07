"""Slow-copy paper book v2 (batch 58, ledger experiment #3).

Advances batch 57's ``slow_copy_book``, which was INCONCLUSIVE:
1/15 wallets eligible, 78 copied trades (< 100 gate), only 5 filled,
and the max-drawdown-% gate proved fragile — peaks of tens of dollars
produced DD readings of 1,607–5,316%.

Changes vs batch 57
-------------------
1. **Dollar drawdown gate** (this module): the % gate is replaced by
   a dollar drawdown compared against the wallet's own trade size —
   ``max_dd_usd <= 5 * median_fill_notional``. See
   :func:`max_drawdown_usd` and CALIBRATION.md for the definition
   and why the % version failed.
2. **Longer window**: 30 days, 2026-11-07 14:00 -> 2026-12-07 14:00
   UTC (two 15-day halves), instead of 20 days.
3. **Markout ranking input**: batch 57's ``markout_scorer``
   ``results.json`` (W2, Nov 26–Dec 6) supplies the 60s/10min
   markout ranking where 1m-candle retention makes fresh 60s
   markouts unmeasurable over the full window. A fresh 10min
   markout (5m candles, ~17-day retention) is re-measured on this
   run's own fills as a recency check.
4. **Fills**: time-paged ``userFillsByTime`` (see run_backtest.py),
   not the 2,000-most-recent ``userFills`` cap that truncated batch
   57's early-window coverage.

Unchanged from batch 57: median hold >= 4h (FIFO-paired round
trips), >= 50 trades, no single coin > 80% of notional volume,
>= 10 realized closes, and the copy mechanics in book.py (ALO at
the leader price, 0.1% slippage cap, $1,000 notional, maker fees).

Reuse: FIFO pairing, fill helpers and the 1m ``CandleLookup`` come
from ``strategies.slow_copy_book.eligibility``; the interval-aware
``CandleCache`` and the dollar-drawdown helper come from
``strategies.markout_scorer`` (batch 57). Only the screening gates
are new here.
"""

from __future__ import annotations

import json
import math

import numpy as np

from strategies.markout_scorer.fetch import CandleCache  # noqa: F401  (re-exported)
from strategies.markout_scorer.markout import (
    max_drawdown_usd as _markout_max_dd_usd,
)
from strategies.markout_scorer.markout import signed_markout_bp  # noqa: F401
from strategies.slow_copy_book.eligibility import (
    CandleLookup,  # noqa: F401  (re-exported for callers/tests)
    fifo_pair,
    fill_notional,
    fill_time_ms,
)

# --- Eligibility thresholds (rationale in CALIBRATION.md) -----------------
MIN_TRADES = 50            # fills in the lookback
MIN_CLOSES = 10            # realized closes needed for a median hold
MIN_MEDIAN_HOLD_H = 4.0    # hours
MAX_COIN_SHARE = 0.80      # max notional share of any single coin
# Dollar-drawdown gate: worst peak-to-trough dollar slide of the
# cumulative net-PnL curve must be <= this many of the wallet's own
# median-size fills. A ratio, not an absolute dollar cap, so a vault
# trading $100k fills is not judged against a wallet trading $500
# fills — the gate measures stability relative to the wallet's own
# trade size.
MAX_DD_PER_MEDIAN_TRADE = 5.0
# Fresh 10min-markout recency check: only gated when at least this
# many fills are measurable on the 5m price grid; fewer means the
# wallet was mostly inactive in the retention window and the check
# is reported as "not measurable" instead of failing it.
MIN_FRESH_600S_FILLS = 20
# Batch-57 ranking input: results.json windows (W2 = Nov 26–Dec 6).
RANKING_WINDOW = "W2"


# --- Dollar drawdown -------------------------------------------------------

def max_drawdown_usd(closes: list[dict]) -> float:
    """Worst peak-to-trough decline (USD, >= 0) of the cumulative
    net-PnL curve over ``closes`` (time-ordered, each with
    ``ts_ms`` and ``pnl_usd``).

    The peak starts at $0, so a curve that never goes positive still
    has a well-defined dollar drawdown (its lowest point) — unlike
    the % version, which is undefined (or explodes) when the peak
    cumulative PnL is zero or tens of dollars. Delegates to the
    markout scorer's dollar-DD helper on the same curve.
    """
    if not closes:
        return 0.0
    curve = [(c["ts_ms"], c["pnl_usd"]) for c in closes]
    return float(_markout_max_dd_usd(curve))


def median_fill_notional(fills: list[dict]) -> float | None:
    """Median notional (USD) of one fill, or None with no fills."""
    notionals = [fill_notional(f) for f in fills if fill_notional(f) > 0]
    if not notionals:
        return None
    return float(np.median(np.array(notionals, dtype=float)))


def dollar_dd_threshold_usd(fills: list[dict]) -> float | None:
    """Dollar-drawdown allowance for a wallet: 5x its median fill
    notional. None when no usable fills (caller fails the gate)."""
    med = median_fill_notional(fills)
    if med is None:
        return None
    return MAX_DD_PER_MEDIAN_TRADE * med


# --- Fresh markouts ----------------------------------------------------------

def fresh_markout(fills: list[dict], price_at_ms,
                  horizon_s: int) -> dict:
    """Notional-weighted signed markout (bp) of ``fills`` at
    ``horizon_s`` seconds against ``price_at_ms`` (a callable
    ``(coin, t_ms) -> price | None``).

    Returns ``{"markout_bp", "n_measurable", "coverage"}`` where
    ``coverage`` is the fraction of total fill notional that had a
    covering price. ``markout_bp`` is None when nothing is
    measurable — reported as missing, never extrapolated.
    """
    total_notional = sum(fill_notional(f) for f in fills)
    weighted = 0.0
    weights = 0.0
    n = 0
    for f in fills:
        m = signed_markout_bp(f, price_at_ms, horizon_s)
        if m is None or not math.isfinite(m):
            continue
        w = fill_notional(f)
        weighted += m * w
        weights += w
        n += 1
    return {
        "markout_bp": (weighted / weights) if weights > 0 else None,
        "n_measurable": n,
        "coverage": (weights / total_notional) if total_notional > 0 else 0.0,
    }


# --- Batch-57 markout ranking -------------------------------------------------

def load_markout_ranking(path: str) -> dict:
    """Batch-57 markout ranking input: {label: {...}} from
    ``strategies/markout_scorer/results.json``.

    Only the W2 (Nov 26–Dec 6) notional-weighted markouts are used:
    60s (1m candles, Dec 3–6 coverage) and 600s (5m candles).
    A missing file / missing window / missing label yields an empty
    dict — the caller then fails the ranking gate explicitly rather
    than silently passing a wallet with no ranking.
    """
    try:
        with open(path) as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    scores = data.get("scores_w2", {}) if isinstance(data, dict) else {}
    out: dict = {}
    for label, s in scores.items():
        if not isinstance(s, dict):
            continue
        out[str(label)] = {
            "markout_60s_bp": s.get("markout_60s_bp"),
            "markout_60s_n": s.get("markout_60s_n", 0),
            "markout_600s_bp": s.get("markout_600s_bp"),
            "markout_600s_n": s.get("markout_600s_n", 0),
            "markout_900s_bp": s.get("markout_900s_bp"),
            "fills_w2": s.get("fills", 0),
        }
    return out


# --- Screening -------------------------------------------------------------

def screen_wallet_v2(label: str, address: str, fills: list[dict],
                     cache_5m: CandleCache | None,
                     cache_1m: CandleCache | None,
                     ranking: dict, n_fetched: int = 0) -> dict:
    """Screen one wallet over the 30-day lookback. Returns a metrics
    dict with ``eligible`` and ``reasons``.

    ``fills`` must already be filtered to the lookback window.
    ``cache_5m`` / ``cache_1m`` are the markout-scorer CandleCaches
    (5m for the fresh 10min markout, 1m for the fresh 60s markout);
    either may be None (fresh markouts then report as unmeasurable).
    ``ranking`` is :func:`load_markout_ranking` output. ``n_fetched``
    is the raw fetched fill count for the wallet.
    """
    reasons: list[str] = []
    flags: list[str] = []
    n_fills = len(fills)
    round_trips, closes = fifo_pair(fills)

    # --- Trade count -------------------------------------------------------
    if n_fills < MIN_TRADES:
        reasons.append(f"only {n_fills} fills (< {MIN_TRADES})")

    # --- Markout ranking (batch 57, W2) ------------------------------------
    rank = ranking.get(label)
    m60_rank = m600_rank = None
    if rank is None:
        reasons.append("no batch-57 W2 markout ranking for this wallet")
    else:
        m60_rank = rank.get("markout_60s_bp")
        m600_rank = rank.get("markout_600s_bp")
        if m60_rank is None or m60_rank <= 0:
            reasons.append(
                f"batch-57 W2 60s markout {m60_rank} bp (must be > 0)")
        if m600_rank is None or m600_rank <= 0:
            reasons.append(
                f"batch-57 W2 10min markout {m600_rank} bp (must be > 0)")

    # --- Fresh markouts (this run's own fills) ----------------------------
    fresh_600 = {"markout_bp": None, "n_measurable": 0, "coverage": 0.0}
    if cache_5m is not None:
        fresh_600 = fresh_markout(fills, cache_5m.price_at_ms, 600)
        if fresh_600["n_measurable"] >= MIN_FRESH_600S_FILLS:
            if (fresh_600["markout_bp"] is None
                    or fresh_600["markout_bp"] <= 0):
                reasons.append(
                    f"fresh 10min markout {fresh_600['markout_bp']} bp "
                    f"(must be > 0, n={fresh_600['n_measurable']})")
        else:
            flags.append(
                f"fresh 10min markout not measurable "
                f"({fresh_600['n_measurable']} fills in 5m retention)")
    else:
        flags.append("no 5m candle cache (fresh 10min markout skipped)")

    fresh_60 = {"markout_bp": None, "n_measurable": 0, "coverage": 0.0}
    if cache_1m is not None:
        fresh_60 = fresh_markout(fills, cache_1m.price_at_ms, 60)
    # Diagnostic only: 1m retention (~3.5 days) is too short to gate
    # a 30-day window on 60s markouts.
    if fresh_60["n_measurable"] < MIN_FRESH_600S_FILLS:
        flags.append(
            f"fresh 60s markout diagnostic only "
            f"({fresh_60['n_measurable']} fills in 1m retention)")

    # --- Dollar drawdown ----------------------------------------------------
    cum_pnl = sum(c["pnl_usd"] for c in closes)
    med_notional = median_fill_notional(fills)
    dd_threshold = dollar_dd_threshold_usd(fills)
    dd_usd: float | None = None
    dd_ratio: float | None = None
    if len(closes) < MIN_CLOSES:
        reasons.append(
            f"only {len(closes)} realized closes (< {MIN_CLOSES}); "
            f"dollar DD not gated without closes")
    elif med_notional is None or dd_threshold is None:
        reasons.append("median fill notional undefined (no usable fills)")
    else:
        dd_usd = max_drawdown_usd(closes)
        dd_ratio = dd_usd / med_notional if med_notional > 0 else None
        if dd_usd > dd_threshold:
            reasons.append(
                f"dollar DD ${dd_usd:,.2f} > ${dd_threshold:,.2f} "
                f"(5x median fill ${med_notional:,.2f}; "
                f"ratio {dd_ratio:.1f}x)")

    # --- Median hold ---------------------------------------------------------
    median_hold_h: float | None = None
    if len(closes) >= MIN_CLOSES:
        median_hold_h = float(np.median([c["hold_s"] for c in closes])) / 3600.0
        if median_hold_h < MIN_MEDIAN_HOLD_H:
            reasons.append(
                f"median hold {median_hold_h:.2f}h (< {MIN_MEDIAN_HOLD_H}h)")

    # --- Coin concentration --------------------------------------------------
    vol_by_coin: dict[str, float] = {}
    for f in fills:
        coin = str(f.get("coin", "") or "")
        vol_by_coin[coin] = vol_by_coin.get(coin, 0.0) + fill_notional(f)
    total_vol = sum(vol_by_coin.values())
    top_coin, top_vol = ("", 0.0)
    if vol_by_coin:
        top_coin, top_vol = max(vol_by_coin.items(), key=lambda kv: kv[1])
    top_share = (top_vol / total_vol) if total_vol > 0 else 0.0
    if top_share > MAX_COIN_SHARE:
        reasons.append(
            f"{top_coin} is {top_share:.0%} of volume (> {MAX_COIN_SHARE:.0%})")

    earliest_ms = min((fill_time_ms(f) for f in fills), default=None)
    latest_ms = max((fill_time_ms(f) for f in fills), default=None)

    return {
        "label": label,
        "address": address,
        "eligible": not reasons,
        "reasons": reasons,
        "flags": flags,
        "n_fetched": n_fetched,
        "n_fills": n_fills,
        "n_closes": len(closes),
        "n_round_trips": len(round_trips),
        "earliest_ms": earliest_ms,
        "latest_ms": latest_ms,
        "rank_60s_bp": m60_rank,
        "rank_600s_bp": m600_rank,
        "fresh_60s_bp": fresh_60["markout_bp"],
        "fresh_60s_n": fresh_60["n_measurable"],
        "fresh_60s_coverage": fresh_60["coverage"],
        "fresh_600s_bp": fresh_600["markout_bp"],
        "fresh_600s_n": fresh_600["n_measurable"],
        "fresh_600s_coverage": fresh_600["coverage"],
        "cum_net_pnl_usd": cum_pnl,
        "max_dd_usd": dd_usd,
        "median_fill_notional_usd": med_notional,
        "dd_threshold_usd": dd_threshold,
        "dd_ratio_median_trades": dd_ratio,
        "median_hold_h": median_hold_h,
        "top_coin": top_coin,
        "top_coin_share": top_share,
        "round_trips": round_trips,
    }


# Re-exported for convenience: the v1 drawdown-% helper is kept only
# so callers can compare the old gate against the new one in tests.
def _legacy_max_drawdown_pct(closes: list[dict]) -> float | None:
    from strategies.slow_copy_book.eligibility import max_drawdown_pct
    return max_drawdown_pct(closes)
