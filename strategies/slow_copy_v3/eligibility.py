"""Slow-copy paper book v3 (batch 59, ledger experiment #3).

Advances batch 58's ``slow_copy_v2``, which was INCONCLUSIVE:
0/15 eligible under its dollar-drawdown gate (``max DD <= 5x the
wallet's median fill notional``). The v2 report itself diagnosed
the failure: the median-fill anchor is fragile to order-splitting
(songer/pakhom median fills are ~$31, so modest drawdowns read as
58x/470x) — a wallet that splits one $10k order into 100 $100
fills looks 100x worse than the same wallet trading whole.

Change vs v2
------------
1. **Robust dollar-drawdown anchor** (this module): the drawdown
   is now compared against the wallet's **30-day gross fill
   volume** — the sum of ``|px * sz|`` over every fill in the
   window — instead of its median fill notional::

       max_dd_usd <= 0.02 * gross_volume_usd

   Gross volume is invariant to order-splitting by construction:
   splitting an order changes the fill count and the median fill
   but not the total dollars traded. The ratio ``DD / volume`` is
   the wallet's worst peak-to-trough slide per dollar traded — the
   capital a follower must reserve per dollar of copied flow — a
   structural scale, independent of PnL sign, trade count, and
   fill granularity. The 2% threshold was fixed a priori (see
   CALIBRATION.md) and is NOT tuned to this run's PnL: at the
   3bp maker round-trip cost it equals ~67 round trips' worth of
   fees per dollar traded — generous headroom over the cost floor
   while still excluding wallets whose worst slide consumes a
   material share of everything they trade.
2. **95-wallet universe**: 15 vaults + top-80 leaderboard by
   30-day volume (rebuilt live via
   ``strategies.markout_universe.fetch.build_universe``), instead
   of the 15 vaults only.
3. **Ranking input**: batch 58's
   ``strategies/markout_universe/results.json`` (``scores_w2``,
   Nov 27–Dec 7), which is the only ranking that covers the
   95-wallet universe. The gate requires the 10min (600s) markout
   AND the 1h (3600s) markout both > 0 — a slow-copy follower
   holds >= 4h, so an edge that has decayed to negative by 1h is
   not an edge the follower can capture. (Batch 57's
   ``markout_scorer/results.json`` covers only the 15 vaults and
   has no 3600s horizon, so it cannot rank this universe.)
4. **Longer window**: 30 days, 2026-11-08 14:00 -> 2026-12-08
   14:00 UTC (two 15-day halves).

Unchanged from v2: median hold >= 4h (FIFO-paired round trips),
>= 50 trades, >= 10 realized closes, no single coin > 80% of
notional volume, fresh 10min-markout recency check (>= 20
measurable fills on the 5m price grid), time-paged
``userFillsByTime`` fills, ALO copy mechanics in book.py, and the
realized/unrealized split in gap_ledger.py.

Reuse: FIFO pairing, fill helpers and the dollar-drawdown helper
come from ``strategies.slow_copy_book.eligibility`` /
``strategies.markout_scorer.markout`` (via slow_copy_v2); the
fresh-markout helper and the 60s/10min ranking loader shape come
from ``strategies.slow_copy_v2.eligibility``. Only the drawdown
anchor, the ranking input, and the universe are new here.
"""

from __future__ import annotations

import json
import math
import re

import numpy as np

from strategies.markout_scorer.fetch import CandleCache  # noqa: F401  (re-exported)
from strategies.markout_scorer.markout import signed_markout_bp  # noqa: F401
from strategies.slow_copy_book.eligibility import (
    CandleLookup,  # noqa: F401  (re-exported for callers/tests)
    fifo_pair,
    fill_notional,
    fill_time_ms,
)
from strategies.slow_copy_v2.eligibility import (
    fresh_markout,  # noqa: F401  (re-exported)
    max_drawdown_usd,  # noqa: F401  (re-exported)
    median_fill_notional,  # noqa: F401  (diagnostic only in v3)
)

# --- Eligibility thresholds (rationale in CALIBRATION.md) -----------------
MIN_TRADES = 50            # fills in the lookback
MIN_CLOSES = 10            # realized closes needed for a median hold
MIN_MEDIAN_HOLD_H = 4.0    # hours
MAX_COIN_SHARE = 0.80      # max notional share of any single coin
# Dollar-drawdown gate: worst peak-to-trough dollar slide of the
# cumulative net-PnL curve must be <= this fraction of the wallet's
# own 30-day gross fill volume. Gross volume is invariant to
# order-splitting; the ratio is the slide per dollar traded.
MAX_DD_PER_GROSS_VOLUME = 0.02
# Fresh 10min-markout recency check: only gated when at least this
# many fills are measurable on the 5m price grid; fewer means the
# wallet was mostly inactive in the retention window and the check
# is reported as "not measurable" instead of failing it.
MIN_FRESH_600S_FILLS = 20
# Batch-58 ranking input: results.json windows (W2 = Nov 27–Dec 7).
RANKING_WINDOW = "W2"
# Regex for the address prefix embedded in leaderboard labels
# ("LB#12 0x85ecf584" -> "0x85ecf584"): ranking lookup matches on
# this prefix, not on the rank number, so a re-ranked leaderboard
# still finds its batch-58 row.
_ADDR_PREFIX_RE = re.compile(r"0x[0-9a-fA-F]{8}")


# --- Gross volume / robust drawdown anchor ---------------------------------

def gross_volume_usd(fills: list[dict]) -> float:
    """Total dollars traded in the window: sum of ``|px * sz|``.

    Invariant to order-splitting: splitting one fill into N
    smaller fills at the same price leaves this sum unchanged,
    while the median fill notional falls ~N-fold. That is the
    whole point of anchoring the drawdown gate on this scale.
    """
    return float(sum(fill_notional(f) for f in fills))


def dd_threshold_usd(fills: list[dict]) -> float:
    """Dollar-drawdown allowance for a wallet: 2% of its 30-day
    gross fill volume. Zero with no fills (caller fails the gate).
    """
    return MAX_DD_PER_GROSS_VOLUME * gross_volume_usd(fills)


def dd_ratio_gross_volume(dd_usd: float, fills: list[dict]) -> float | None:
    """Worst slide per dollar traded (None with no volume)."""
    vol = gross_volume_usd(fills)
    if vol <= 0:
        return None
    return dd_usd / vol


def address_prefix(label: str) -> str | None:
    """The 10-char address prefix in a leaderboard label, if any."""
    m = _ADDR_PREFIX_RE.search(str(label or ""))
    return m.group(0).lower() if m else None


# --- Batch-58 markout ranking -------------------------------------------------

def load_markout_ranking(path: str) -> dict:
    """Batch-58 markout ranking input: {label: {...}} from
    ``strategies/markout_universe/results.json``.

    Only the W2 (Nov 27–Dec 7) notional-weighted markouts are used:
    600s (10min) and 3600s (1h). Each entry also carries its
    address prefix so the caller can match a re-ranked leaderboard
    label to the batch-58 row. A missing file / missing window /
    missing label yields an empty dict — the caller then fails the
    ranking gate explicitly rather than silently passing a wallet
    with no ranking.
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
            "markout_600s_bp": s.get("markout_600s_bp"),
            "markout_600s_n": s.get("markout_600s_n", 0),
            "markout_3600s_bp": s.get("markout_3600s_bp"),
            "markout_3600s_n": s.get("markout_3600s_n", 0),
            "fills_w2": s.get("fills", 0),
            "net_pnl_w2_usd": s.get("net_pnl_usd"),
            "max_dd_w2_usd": s.get("max_dd_usd"),
            "addr_prefix": address_prefix(str(label)),
        }
    return out


def lookup_ranking(ranking: dict, label: str, address: str) -> dict | None:
    """Find a wallet's batch-58 ranking row.

    Exact label match first (vaults, stable names); then the
    address prefix of the live label against the prefix stored on
    each ranking row (leaderboard labels embed the rank, which
    shifts when the file is re-fetched). Returns None when the
    wallet has no batch-58 row — the caller fails the gate.
    """
    if label in ranking:
        return ranking[label]
    prefix = address_prefix(label) or str(address or "")[:10].lower()
    if not prefix:
        return None
    for row in ranking.values():
        if row.get("addr_prefix") == prefix:
            return row
    return None


# --- Screening -------------------------------------------------------------

def screen_wallet_v3(label: str, address: str, fills: list[dict],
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

    # --- Markout ranking (batch 58, W2) ------------------------------------
    rank = lookup_ranking(ranking, label, address)
    m600_rank = m3600_rank = None
    if rank is None:
        reasons.append("no batch-58 W2 markout ranking for this wallet")
    else:
        m600_rank = rank.get("markout_600s_bp")
        m3600_rank = rank.get("markout_3600s_bp")
        if m600_rank is None or m600_rank <= 0:
            reasons.append(
                f"batch-58 W2 10min markout {m600_rank} bp (must be > 0)")
        if m3600_rank is None or m3600_rank <= 0:
            reasons.append(
                f"batch-58 W2 1h markout {m3600_rank} bp (must be > 0)")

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

    # --- Dollar drawdown vs gross volume ------------------------------------
    cum_pnl = sum(c["pnl_usd"] for c in closes)
    gross_vol = gross_volume_usd(fills)
    dd_threshold = dd_threshold_usd(fills)
    med_notional = median_fill_notional(fills)  # diagnostic: v2 anchor
    dd_usd: float | None = None
    dd_ratio: float | None = None
    dd_ratio_v2: float | None = None  # v2's median-fill ratio, diagnostic
    if len(closes) < MIN_CLOSES:
        reasons.append(
            f"only {len(closes)} realized closes (< {MIN_CLOSES}); "
            f"dollar DD not gated without closes")
    elif gross_vol <= 0:
        reasons.append("gross fill volume is zero (no usable fills)")
    else:
        dd_usd = max_drawdown_usd(closes)
        dd_ratio = dd_ratio_gross_volume(dd_usd, fills)
        if med_notional:
            dd_ratio_v2 = dd_usd / med_notional if med_notional > 0 else None
        if dd_usd > dd_threshold:
            reasons.append(
                f"dollar DD ${dd_usd:,.2f} > ${dd_threshold:,.2f} "
                f"(2% of gross volume ${gross_vol:,.2f}; "
                f"ratio {dd_ratio:.2%} of volume)")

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
        "rank_600s_bp": m600_rank,
        "rank_3600s_bp": m3600_rank,
        "fresh_60s_bp": fresh_60["markout_bp"],
        "fresh_60s_n": fresh_60["n_measurable"],
        "fresh_60s_coverage": fresh_60["coverage"],
        "fresh_600s_bp": fresh_600["markout_bp"],
        "fresh_600s_n": fresh_600["n_measurable"],
        "fresh_600s_coverage": fresh_600["coverage"],
        "cum_net_pnl_usd": cum_pnl,
        "max_dd_usd": dd_usd,
        "gross_volume_usd": gross_vol,
        "dd_threshold_usd": dd_threshold,
        "dd_ratio_gross_volume": dd_ratio,
        "median_fill_notional_usd": med_notional,
        "dd_ratio_median_trades": dd_ratio_v2,
        "median_hold_h": median_hold_h,
        "top_coin": top_coin,
        "top_coin_share": top_share,
        "round_trips": round_trips,
    }
