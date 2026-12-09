"""Slow-copy paper book v4 (batch 60, ledger experiment #3).

Advances batch 59's ``slow_copy_v3`` on the three points named
in the package docstring. The screening change that matters
most is the ORDER:

**Fills-first gating.** v3 screened markout ranking first and
only then discovered its book could not fill: 20.6% of copied
trades filled (431/2,095), the follower filled the losers and
missed the winners past the 0.1% slippage cap, and realized net
was -$461.95. This version screens fill feasibility FIRST —
median hold >= 4h AND expected ALO fill rate under the
trade-through model — and only then spends markout ranking on
the wallets that can actually be followed:

1. **Counts** — >= 50 fills, >= 10 realized closes (data
   sufficiency; without closes there is no hold or DD).
2. **Median hold >= 4h** (FIFO-paired round trips) — the
   ledger's uncopyable-fast-trader screen.
3. **Expected ALO fill rate >= 15%** (both legs) under the
   v4 trade-through fill model on the wallet's in-scope
   (BTC/ETH/HYPE) completed round trips; >= 20 in-scope round
   trips needed to estimate it. The 15% floor is fixed a
   priori (see CALIBRATION.md): v3's realized both-legs rate
   was 20.6% under the LOOSER touch model, so a wallet whose
   trade-through rate is below 15% is not fillable at any
   useful rate. A wallet that fails here never reaches the
   markout screen — its edge is uncopyable from this machine,
   however positive its markouts are.
4. **Coin concentration <= 80%** of notional volume.
5. **Markout ranking** (this batch's ``markout_v2`` results):
   600s markout > 0 in BOTH 10-day windows (persistence at the
   horizon closest to the follower's >= 4h hold), 300s > 0 in
   W2 (recency), and — when the wallet qualifies in the 60s
   replication split (>= 10 fills in each half) — 60s > 0 in
   R2. When the 60s split is not measurable for a wallet it is
   flagged, not failed (1m coverage is Dec 5-9 only).
6. **Dollar drawdown <= 2% of 30-day gross fill volume** (the
   v3 robust anchor, unchanged).

Ranking input: ``strategies/markout_v2/results.json`` (this
batch), ``scores_w1`` / ``scores_w2`` (10-day windows, 300s /
600s) and ``scores_r1`` / ``scores_r2`` (archive-span
replication split, 60s). Lookup is by exact label first, then
by the 10-char address prefix embedded in leaderboard labels
(same re-rank-proof matching as v3).

Unchanged from v3: FIFO pairing, gross-volume DD anchor,
hold/count/concentration thresholds, $1,000/trade, ALO at the
leader's price or better, 0.1% slippage cap, exits mirrored
exactly. The fill MODEL is new (trade-through, see
fill_model.py); the thresholds it is judged against are not.
"""

from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd

from strategies.slow_copy_book.eligibility import (  # noqa: F401
    fifo_pair,
    fill_notional,
    fill_time_ms,
)
from strategies.slow_copy_v2.eligibility import (  # noqa: F401
    max_drawdown_usd,
    median_fill_notional,
)
from strategies.slow_copy_v3.eligibility import (  # noqa: F401
    dd_ratio_gross_volume,
    dd_threshold_usd,
    gross_volume_usd,
)
from strategies.slow_copy_v4 import fill_model as FM  # noqa: E402
from strategies.slow_copy_v4.book import COINS  # noqa: E402

# --- Eligibility thresholds (rationale in CALIBRATION.md) -----------------
MIN_TRADES = 50            # fills in the lookback
MIN_CLOSES = 10            # realized closes needed for a median hold
MIN_MEDIAN_HOLD_H = 4.0    # hours
MAX_COIN_SHARE = 0.80      # max notional share of any single coin
# Dollar-drawdown gate: worst peak-to-trough dollar slide of the
# cumulative net-PnL curve must be <= this fraction of the wallet's
# own 30-day gross fill volume (v3's robust anchor, unchanged).
MAX_DD_PER_GROSS_VOLUME = 0.02
# Fills-first gate: expected both-legs ALO fill rate under the
# trade-through model must clear this floor. v3 realized 20.6%
# under the looser touch model; below 15% the wallet is not
# fillable at a useful rate.
MIN_EXPECTED_FILL_RATE = 0.15
# In-scope round trips needed to estimate the fill rate at all.
MIN_IN_SCOPE_TRIPS = 20
# 60s replication qualification: >= 10 fills in each split half.
MIN_REPL_FILLS = 10

_ADDR_PREFIX_RE = re.compile(r"0x[0-9a-fA-F]{8}")


def address_prefix(label: str) -> str | None:
    """The 10-char address prefix in a leaderboard label, if any."""
    m = _ADDR_PREFIX_RE.search(str(label or ""))
    return m.group(0).lower() if m else None


# --- markout_v2 ranking ------------------------------------------------------

def load_markout_v2_ranking(path: str) -> dict:
    """This batch's markout_v2 ranking input: {label: {...}} from
    ``strategies/markout_v2/results.json``.

    Only the notional-weighted markouts are used: 600s (10min) in
    both 10-day windows, 300s (5min) in W2, and 60s in the
    archive-span replication split (R1/R2). Each entry also
    carries its address prefix so the caller can match a
    re-ranked leaderboard label to the v2 row. A missing file /
    missing window / missing label yields an empty dict — the
    caller then fails the ranking gate explicitly rather than
    silently passing a wallet with no ranking.
    """
    try:
        with open(path) as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    w1 = data.get("scores_w1", {}) or {}
    w2 = data.get("scores_w2", {}) or {}
    r1 = data.get("scores_r1", {}) or {}
    r2 = data.get("scores_r2", {}) or {}
    labels = set(w1) | set(w2) | set(r1) | set(r2)
    out: dict = {}
    for label in labels:
        s1 = w1.get(label, {}) if isinstance(w1.get(label), dict) else {}
        s2 = w2.get(label, {}) if isinstance(w2.get(label), dict) else {}
        q1 = r1.get(label, {}) if isinstance(r1.get(label), dict) else {}
        q2 = r2.get(label, {}) if isinstance(r2.get(label), dict) else {}
        out[str(label)] = {
            "w1_600s_bp": s1.get("markout_600s_bp"),
            "w1_600s_n": s1.get("markout_600s_n", 0),
            "w1_fills": s1.get("fills", 0),
            "w2_600s_bp": s2.get("markout_600s_bp"),
            "w2_600s_n": s2.get("markout_600s_n", 0),
            "w2_300s_bp": s2.get("markout_300s_bp"),
            "w2_300s_n": s2.get("markout_300s_n", 0),
            "w2_fills": s2.get("fills", 0),
            "r1_60s_bp": q1.get("markout_60s_bp"),
            "r1_60s_n": q1.get("markout_60s_n", 0),
            "r1_fills": q1.get("fills", 0),
            "r2_60s_bp": q2.get("markout_60s_bp"),
            "r2_60s_n": q2.get("markout_60s_n", 0),
            "r2_fills": q2.get("fills", 0),
            "addr_prefix": address_prefix(str(label)),
        }
    return out


def lookup_ranking(ranking: dict, label: str, address: str) -> dict | None:
    """Find a wallet's markout_v2 ranking row.

    Exact label match first (vaults, stable names); then the
    address prefix of the live label against the prefix stored
    on each ranking row (leaderboard labels embed the rank,
    which shifts when the file is re-fetched). Returns None
    when the wallet has no v2 row — the caller fails the gate.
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


# --- Screening (fills-first order) -------------------------------------------

def screen_wallet_v4(label: str, address: str, fills: list[dict],
                     candles: dict[str, pd.DataFrame] | None,
                     ranking: dict, n_fetched: int = 0) -> dict:
    """Screen one wallet over the 30-day lookback. Returns a metrics
    dict with ``eligible`` and ``reasons`` (in gate order: counts,
    hold, fill rate, concentration, markout ranking, drawdown).

    ``fills`` must already be filtered to the lookback window.
    ``candles`` is the local 1h cache (BTC/ETH/HYPE) for the
    fill-rate estimate; None means the fill rate is not estimable
    (the wallet fails the fill gate explicitly). ``ranking`` is
    :func:`load_markout_v2_ranking` output. ``n_fetched`` is the
    raw fetched fill count for the wallet.
    """
    reasons: list[str] = []
    flags: list[str] = []
    n_fills = len(fills)
    round_trips, closes = fifo_pair(fills)

    # --- 1. Trade count -------------------------------------------------------
    if n_fills < MIN_TRADES:
        reasons.append(f"only {n_fills} fills (< {MIN_TRADES})")

    # --- 2. Median hold (fills-first: before any markout ranking) ------------
    median_hold_h: float | None = None
    if len(closes) < MIN_CLOSES:
        reasons.append(
            f"only {len(closes)} realized closes (< {MIN_CLOSES}); "
            f"hold and DD not gated without closes")
    else:
        median_hold_h = float(np.median([c["hold_s"] for c in closes])) / 3600.0
        if median_hold_h < MIN_MEDIAN_HOLD_H:
            reasons.append(
                f"median hold {median_hold_h:.2f}h (< {MIN_MEDIAN_HOLD_H}h)")

    # --- 3. Expected ALO fill rate (fills-first) ------------------------------
    in_scope = [rt for rt in round_trips if rt["coin"] in COINS]
    fill_rate = {"n_trips": len(in_scope), "n_entry_filled": 0,
                 "n_both_filled": 0, "entry_fill_rate": None,
                 "both_fill_rate": None,
                 "exit_fill_rate_given_entry": None,
                 "touch_both_fill_rate": None, "miss_reasons": {}}
    if candles is None:
        reasons.append("no local 1h candles (fill rate not estimable)")
    elif len(in_scope) < MIN_IN_SCOPE_TRIPS:
        reasons.append(
            f"only {len(in_scope)} in-scope round trips "
            f"(< {MIN_IN_SCOPE_TRIPS}); fill rate not estimable")
    else:
        fill_rate = FM.estimate_fill_rate(in_scope, candles)
        rate = fill_rate["both_fill_rate"]
        if rate is None or rate < MIN_EXPECTED_FILL_RATE:
            reasons.append(
                f"expected ALO fill rate {rate} "
                f"(< {MIN_EXPECTED_FILL_RATE:.0%}, n="
                f"{fill_rate['n_trips']} in-scope trips)")

    # --- 4. Coin concentration --------------------------------------------------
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

    # --- 5. Markout ranking (markout_v2, this batch) ---------------------------
    rank = lookup_ranking(ranking, label, address)
    rank_summary: dict = {"w1_600s_bp": None, "w2_600s_bp": None,
                          "w2_300s_bp": None, "r1_60s_bp": None,
                          "r2_60s_bp": None}
    if rank is None:
        reasons.append("no markout_v2 ranking for this wallet")
    else:
        rank_summary = {
            "w1_600s_bp": rank.get("w1_600s_bp"),
            "w2_600s_bp": rank.get("w2_600s_bp"),
            "w2_300s_bp": rank.get("w2_300s_bp"),
            "r1_60s_bp": rank.get("r1_60s_bp"),
            "r2_60s_bp": rank.get("r2_60s_bp"),
        }
        m1 = rank.get("w1_600s_bp")
        m2 = rank.get("w2_600s_bp")
        m3 = rank.get("w2_300s_bp")
        if m1 is None or m1 <= 0:
            reasons.append(
                f"markout_v2 W1 10min markout {m1} bp (must be > 0)")
        if m2 is None or m2 <= 0:
            reasons.append(
                f"markout_v2 W2 10min markout {m2} bp (must be > 0)")
        if m3 is None or m3 <= 0:
            reasons.append(
                f"markout_v2 W2 5min markout {m3} bp (must be > 0)")
        # 60s replication recency: gated only when measurable.
        r1_fills = rank.get("r1_fills", 0) or 0
        r2_fills = rank.get("r2_fills", 0) or 0
        r2_60 = rank.get("r2_60s_bp")
        if r1_fills >= MIN_REPL_FILLS and r2_fills >= MIN_REPL_FILLS:
            if r2_60 is None or r2_60 <= 0:
                reasons.append(
                    f"markout_v2 60s replication R2 {r2_60} bp "
                    f"(must be > 0, n={r2_fills})")
        else:
            flags.append(
                f"60s replication not measurable "
                f"(R1 fills {r1_fills}, R2 fills {r2_fills})")

    # --- 6. Dollar drawdown vs gross volume (v3 anchor, unchanged) ---------------
    cum_pnl = sum(c["pnl_usd"] for c in closes)
    gross_vol = gross_volume_usd(fills)
    dd_threshold = dd_threshold_usd(fills)
    med_notional = median_fill_notional(fills)  # diagnostic: v2 anchor
    dd_usd: float | None = None
    dd_ratio: float | None = None
    dd_ratio_v2: float | None = None  # v2's median-fill ratio, diagnostic
    if len(closes) >= MIN_CLOSES and gross_vol > 0:
        dd_usd = max_drawdown_usd(closes)
        dd_ratio = dd_ratio_gross_volume(dd_usd, fills)
        if med_notional:
            dd_ratio_v2 = dd_usd / med_notional if med_notional > 0 else None
        if dd_usd > dd_threshold:
            reasons.append(
                f"dollar DD ${dd_usd:,.2f} > ${dd_threshold:,.2f} "
                f"(2% of gross volume ${gross_vol:,.2f}; "
                f"ratio {dd_ratio:.2%} of volume)")

    earliest_ms = min((fill_time_ms(f) for f in fills), default=None)
    latest_ms = max((fill_time_ms(f) for f in fills), default=None)

    # Wallet-labeled in-scope round trips for the book.
    wallet_trips = [dict(rt, wallet=label) for rt in in_scope]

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
        "n_in_scope_trips": len(in_scope),
        "earliest_ms": earliest_ms,
        "latest_ms": latest_ms,
        "median_hold_h": median_hold_h,
        "fill_rate": fill_rate,
        "top_coin": top_coin,
        "top_coin_share": top_share,
        "rank_600s_w1_bp": rank_summary["w1_600s_bp"],
        "rank_600s_w2_bp": rank_summary["w2_600s_bp"],
        "rank_300s_w2_bp": rank_summary["w2_300s_bp"],
        "rank_60s_r1_bp": rank_summary["r1_60s_bp"],
        "rank_60s_r2_bp": rank_summary["r2_60s_bp"],
        "cum_net_pnl_usd": cum_pnl,
        "max_dd_usd": dd_usd,
        "gross_volume_usd": gross_vol,
        "dd_threshold_usd": dd_threshold,
        "dd_ratio_gross_volume": dd_ratio,
        "median_fill_notional_usd": med_notional,
        "dd_ratio_median_trades": dd_ratio_v2,
        "round_trips": wallet_trips,
    }
