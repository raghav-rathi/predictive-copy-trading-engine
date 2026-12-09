"""Strict-fill ALO paper runner for forward-paper v2 (batch 60, OOS day 2).

Same book as v1 (``strategies/forward_graduation``): the graduated
``day_of_week_effect`` + ``hammer`` on BTC/ETH/HYPE under the 9bp
maker-with-adverse-selection-haircut cost model, $10k per
(strategy, coin) book, OOS clock started 2026-12-07T14:00:00Z.
The ONLY change from v1 is the fill rule: v2 fills only on a
strict trade-through (see ``maker_fill_v2.py``) — a touch of the
limit price no longer counts as a fill.

State: ``forward_week_ledger_v2.json`` in this package. It is
SEEDED from batch 59's v1 state file
(``strategies/forward_graduation/paper_state.json``) — read-only
source, never written to — copying each book's equity, open
position, pending orders, stats, fills, and
``last_processed_t`` (2026-12-08T13:00:00Z) verbatim, so the v2
run continues exactly where v1 stopped: it replays only bars
newer than that watermark (2026-12-08 14:00 UTC ->
2026-12-09 13:00 UTC, the 24 new bars). Re-running on the same
bars changes nothing (idempotent).

Signal / indicator / risk logic is imported from the two
strategies' own modules and the cost model from
``strategies.execution_ab`` — never re-implemented here. The
replay engine below is adapted from v1's
``runner.replay_coin_alo`` with the single fill-rule change;
everything else (exit trigger rules, sizing, re-posting of
cancelled exits, fill dict shape) is identical so the two runs
are directly comparable.

Paper only. Nothing here touches live execution.
"""

from __future__ import annotations

import copy
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from strategies import base as B
from strategies.execution_ab.cost_models import with_costs
from strategies.forward_graduation.runner import (
    COINS,
    OOS_START_ISO,
    OOS_START_MS,
    STRATEGIES,
    prepare_frame,
)
from strategies.forward_paper.harness import summarize_fills

from .maker_fill_v2 import (
    COST_MODEL,
    MAX_FILL_BARS,
    ROUND_TRIP_BP,
    gross_pnl_usd,
    round_trip_fees_usd,
    trades_through_strict,
)

#: Repo-root data dir, resolved from this file (never from CWD).
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "candles"

#: Batch-59 v1 state file — the seed source (read-only).
V1_STATE_PATH = (
    Path(__file__).resolve().parents[2]
    / "strategies" / "forward_graduation" / "paper_state.json"
)

#: This package's own state file (written by run_forward_v2.py).
STATE_PATH = Path(__file__).resolve().parent / "forward_week_ledger_v2.json"

START_EQUITY = 10_000.0
HOUR_MS = 3_600_000

#: OOS day-2 slice: the bars v1 had not processed yet.
#: v1's watermark is 2026-12-08T13:00:00Z (t=1796734800000);
#: the cache's last bar is 2026-12-09T13:00:00Z (t=1796821200000).
DAY2_START_MS = 1796738400000  # 2026-12-08T14:00:00Z
DAY2_END_MS = 1796824800000    # 2026-12-09T14:00:00Z (exclusive)

STATE_SCHEMA_VERSION = 1
FILL_MODEL = "strict_trade_through"


def _ts_iso(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def _bool_col(df: pd.DataFrame, name: str, n: int) -> np.ndarray:
    """Boolean signal column as a plain bool array (pandas-3 safe).

    Missing column -> all False. NaN/None entries -> False, via
    an explicit ``fillna`` — never a string-vs-NaN comparison.
    """
    if name not in df.columns:
        return np.zeros(n, dtype=bool)
    return df[name].fillna(False).to_numpy(dtype=bool)


def _new_position(side: str, qty: float, entry: float, stop: float,
                  target: float | None, atr_v: float, peak: float,
                  entry_idx: int, entry_t: int, post_idx: int) -> dict:
    return {
        "side": side,
        "qty": float(qty),
        "entry": float(entry),
        "stop": float(stop),
        "target": (None if target is None else float(target)),
        "atr_v": float(atr_v),
        "peak": float(peak),
        "entry_idx": int(entry_idx),
        "entry_t": int(entry_t),
        "entry_post_idx": int(post_idx),
        "exit_requested": False,
        "exit_reason": None,
        "exit_first_request_idx": None,
        "exit_first_request_t": None,
        "exit_reposts": 0,
    }


def replay_coin_alo_strict(df: pd.DataFrame, risk, coin: str, slug: str,
                           start_idx: int, warmup: int = 0,
                           start_equity: float = START_EQUITY,
                           book: dict | None = None,
                           as_of: str = "") -> dict:
    """Replay one (strategy, coin) bar-by-bar with STRICT ALO fills.

    Identical to v1's ``replay_coin_alo`` except every fill check
    uses :func:`maker_fill_v2.trades_through_strict`: a limit order
    fills only when a bar's range goes strictly past the limit
    price within 6 bars. A touch (``low == limit`` / ``high ==
    limit``) does NOT fill. Entry/exit trigger rules, sizing,
    stops, trails, max hold, and the 9bp haircut cost model are
    unchanged from v1.
    """
    o = df["o"].to_numpy(dtype=float)
    h = df["h"].to_numpy(dtype=float)
    l = df["l"].to_numpy(dtype=float)
    c = df["c"].to_numpy(dtype=float)
    t = df["t"].to_numpy(dtype=np.int64)
    n = len(df)

    le = _bool_col(df, "long_entry", n)
    se = _bool_col(df, "short_entry", n)
    lx = _bool_col(df, "long_exit", n)
    sx = _bool_col(df, "short_exit", n)
    a = B.atr(df["h"], df["l"], df["c"], risk.atr_window).to_numpy(dtype=float)

    if book is not None:
        equity = float(book["equity"])
        pos = copy.deepcopy(book["position"]) if book.get("position") else None
        pend_entry = (copy.deepcopy(book["pending_entry"])
                      if book.get("pending_entry") else None)
        pend_exit = (copy.deepcopy(book["pending_exit"])
                     if book.get("pending_exit") else None)
        stats = dict(book.get("stats") or _zero_stats())
    else:
        equity = float(start_equity)
        pos = None
        pend_entry = None
        pend_exit = None
        stats = _zero_stats()
    equity_start = equity

    eq_curve = np.full(n, np.nan)
    fills: list[dict] = []

    for i in range(start_idx, n):
        # 1) pending EXIT fill check (strict trade-through).
        if pos is not None and pend_exit is not None:
            exit_side = "short" if pos["side"] == "long" else "long"
            if trades_through_strict(exit_side, pend_exit["limit"], h[i], l[i]):
                exit_px = float(pend_exit["limit"])
                qty = pos["qty"]
                gross = gross_pnl_usd(pos["side"], pos["entry"], exit_px, qty)
                fees = round_trip_fees_usd(pos["entry"], exit_px, qty,
                                           risk.fee_rate, risk.slippage_rate)
                net = gross - fees
                equity += net
                fills.append({
                    "date": _ts_iso(int(t[pos["entry_idx"]]))[:10],
                    "entry_ts": _ts_iso(int(t[pos["entry_idx"]])),
                    "exit_ts": _ts_iso(int(t[i])),
                    "entry_t": int(t[pos["entry_idx"]]),
                    "exit_t": int(t[i]),
                    "coin": coin,
                    "strategy": slug,
                    "side": pos["side"],
                    "entry_price": float(pos["entry"]),
                    "exit_price": exit_px,
                    "qty": float(qty),
                    "bars_held": int(i - pos["entry_idx"]),
                    "gross_pnl_usd": float(gross),
                    "fees_usd": float(fees),
                    "net_pnl_usd": float(net),
                    "exit_reason": pos.get("exit_reason") or pend_exit["reason"],
                    "cost_model": COST_MODEL.name,
                    "round_trip_bp": ROUND_TRIP_BP,
                    "execution": "maker_alo_strict",
                    "fill_model": FILL_MODEL,
                    "fill_window_bars": MAX_FILL_BARS,
                    "entry_limit_px": float(pos["entry"]),
                    "exit_limit_px": float(pend_exit["limit"]),
                    "entry_wait_bars": int(pos["entry_idx"] - pos["entry_post_idx"]),
                    # A fill implies an exit was requested first, so
                    # exit_first_request_idx is always set here.
                    "exit_wait_bars": int(i - pos["exit_first_request_idx"]),
                    "exit_reposts": int(pos.get("exit_reposts", 0)),
                    "as_of": as_of,
                })
                stats["exits_filled"] += 1
                pos = None
                pend_exit = None
            elif i >= pend_exit["post_idx"] + MAX_FILL_BARS:
                # Last window bar, no fill: cancel; the exit stays
                # latched on the position and is re-posted below.
                pend_exit = None
                stats["exits_cancelled"] += 1

        # 2) exit evaluation for an open position with no pending exit.
        #    Same trigger rules as v1 / the house harness (hard stop,
        #    target, chandelier trail, max hold, signal exit), decided
        #    at bar i's close and posted as a limit at close[i].
        if pos is not None and pend_exit is None:
            side = pos["side"]
            reason = None
            if side == "long":
                if l[i] <= pos["stop"]:
                    reason = "stop"
                elif pos["target"] is not None and h[i] >= pos["target"]:
                    reason = "target"
                else:
                    if risk.trail_atr_mult:
                        pos["peak"] = max(pos["peak"], h[i])
                        trail = pos["peak"] - risk.trail_atr_mult * pos["atr_v"]
                        pos["stop"] = max(pos["stop"], trail)
            else:
                if h[i] >= pos["stop"]:
                    reason = "stop"
                elif pos["target"] is not None and l[i] <= pos["target"]:
                    reason = "target"
                else:
                    if risk.trail_atr_mult:
                        pos["peak"] = min(pos["peak"], l[i])
                        trail = pos["peak"] + risk.trail_atr_mult * pos["atr_v"]
                        pos["stop"] = min(pos["stop"], trail)
            if reason is None and risk.max_hold_bars and i - pos["entry_idx"] >= risk.max_hold_bars:
                reason = "max_hold"
            if reason is None and i > 0:
                if (side == "long" and lx[i - 1]) or (side == "short" and sx[i - 1]):
                    reason = "signal"
            if reason is not None or pos["exit_requested"]:
                repost = bool(pos["exit_requested"])
                if reason is not None:
                    pos["exit_requested"] = True
                    if pos["exit_first_request_idx"] is None:
                        pos["exit_first_request_idx"] = int(i)
                        pos["exit_first_request_t"] = int(t[i])
                        pos["exit_reason"] = reason
                if repost:
                    pos["exit_reposts"] = int(pos.get("exit_reposts", 0)) + 1
                pend_exit = {
                    "limit": float(c[i]),
                    "reason": pos.get("exit_reason") or reason or "signal",
                    "post_t": int(t[i]),
                    "post_idx": int(i),
                }
                stats["exits_posted"] += 1

        # 3) pending ENTRY fill check (strict trade-through).
        if pos is None and pend_entry is not None:
            if trades_through_strict(pend_entry["side"], pend_entry["limit"], h[i], l[i]):
                side = pend_entry["side"]
                pos = _new_position(
                    side=side, qty=pend_entry["qty"], entry=pend_entry["limit"],
                    stop=pend_entry["stop"], target=pend_entry["target"],
                    atr_v=pend_entry["atr_v"],
                    peak=h[i] if side == "long" else l[i],
                    entry_idx=i, entry_t=int(t[i]), post_idx=pend_entry["post_idx"])
                stats["entries_filled"] += 1
                pend_entry = None
            elif i >= pend_entry["post_idx"] + MAX_FILL_BARS:
                # Last window bar, no fill: cancel; the signal is
                # consumed — no trade, no retry on that signal.
                pend_entry = None
                stats["entries_cancelled"] += 1

        # 4) new entry posting: signal on bar i posts a limit at
        #    close[i] (known at bar i's close — no lookahead).
        #    The earliest fill is bar i+1.
        if pos is None and pend_entry is None and i >= warmup:
            sig_long = bool(le[i]) and risk.allow_longs
            sig_short = bool(se[i]) and risk.allow_shorts
            if sig_long or sig_short:
                side = "long" if sig_long else "short"
                atr_v = a[i]
                if (atr_v is not None and not pd.isna(atr_v)
                        and np.isfinite(atr_v) and atr_v > 0):
                    stop_dist = risk.stop_atr_mult * atr_v
                    risk_usd = equity * risk.risk_frac
                    notional = min(risk_usd / (stop_dist / c[i]),
                                   equity * risk.max_leverage)
                    qty = notional / c[i]
                    if qty > 0:
                        stop = c[i] - stop_dist if side == "long" else c[i] + stop_dist
                        target = None
                        if risk.target_atr_mult:
                            target = (c[i] + risk.target_atr_mult * atr_v
                                      if side == "long"
                                      else c[i] - risk.target_atr_mult * atr_v)
                        pend_entry = {
                            "side": side,
                            "limit": float(c[i]),
                            "qty": float(qty),
                            "stop": float(stop),
                            "target": (None if target is None else float(target)),
                            "atr_v": float(atr_v),
                            "post_t": int(t[i]),
                            "post_idx": int(i),
                            "signal_t": int(t[i]),
                        }
                        stats["entries_posted"] += 1

        # 5) mark equity at the close.
        mtm = equity
        if pos is not None:
            q = pos["qty"]
            mtm = equity + ((c[i] - pos["entry"]) * q if pos["side"] == "long"
                            else (pos["entry"] - c[i]) * q)
        eq_curve[i] = mtm

    open_position = None
    if pos is not None:
        open_position = {
            "coin": coin,
            "strategy": slug,
            "side": pos["side"],
            "entry_price": float(pos["entry"]),
            "qty": float(pos["qty"]),
            "entry_ts": _ts_iso(int(t[pos["entry_idx"]])),
            "entry_t": int(t[pos["entry_idx"]]),
            "bars_held": int(n - 1 - pos["entry_idx"]),
            "stop": float(pos["stop"]),
            "exit_requested": bool(pos["exit_requested"]),
            "exit_reason": pos.get("exit_reason"),
            "mark_to_market_usd": float(eq_curve[n - 1] - equity),
            "as_of": as_of,
        }

    eq_s = pd.Series(eq_curve[start_idx:], index=t[start_idx:])
    eq_s = eq_s.ffill().fillna(float(equity_start))
    return {
        "fills": fills,
        "equity": eq_s,
        "open_position": open_position,
        "position": pos,
        "pending_entry": pend_entry,
        "pending_exit": pend_exit,
        "stats": stats,
        "equity_end": float(equity),
        "bars_replayed": int(n - start_idx),
        "window_start_t": int(t[start_idx]) if n > start_idx else None,
        "window_end_t": int(t[n - 1]) if n else None,
    }


def _zero_stats() -> dict:
    return {
        "entries_posted": 0,
        "entries_filled": 0,
        "entries_cancelled": 0,
        "exits_posted": 0,
        "exits_filled": 0,
        "exits_cancelled": 0,
    }


# ---------------------------------------------------------------------------
# v2 state file (seeded from v1, never overwriting it)
# ---------------------------------------------------------------------------

def _book_key(slug: str, coin: str) -> str:
    return f"{slug}|{coin}"


def new_state(oos_start_ms: int = OOS_START_MS) -> dict:
    return {
        "schema_version": STATE_SCHEMA_VERSION,
        "book": "forward_paper_v2",
        "fill_model": FILL_MODEL,
        "cost_model": COST_MODEL.name,
        "round_trip_bp": ROUND_TRIP_BP,
        "fill_window_bars": MAX_FILL_BARS,
        "execution": "maker_alo_strict",
        "oos_start": _ts_iso(int(oos_start_ms)),
        "oos_start_ms": int(oos_start_ms),
        "start_equity_per_book": START_EQUITY,
        "seeded_from": "strategies/forward_graduation/paper_state.json",
        "seed_last_processed_t": None,
        "last_updated": None,
        "runs": [],
        "books": {},
    }


def new_book(slug: str, coin: str) -> dict:
    return {
        "strategy": slug,
        "coin": coin,
        "equity": float(START_EQUITY),
        "last_processed_t": None,
        "position": None,
        "pending_entry": None,
        "pending_exit": None,
        "stats": _zero_stats(),
        "fills": [],
    }


def seed_state(v1_path: str | Path = V1_STATE_PATH) -> dict:
    """Build a fresh v2 state by copying batch 59's v1 books verbatim.

    The v1 file is read-only here. Each book's equity, open
    position, pending orders, stats, fills, and watermark are
    copied as-is, so the v2 run continues exactly where v1
    stopped. A v1 book whose watermark is missing starts flat
    at the OOS start (same as v1's own fresh-book path).
    """
    with open(v1_path, "r", encoding="utf-8") as fh:
        v1 = json.load(fh)
    state = new_state(oos_start_ms=int(v1.get("oos_start_ms", OOS_START_MS)))
    state["seed_last_processed_t"] = None
    watermarks = []
    for slug in STRATEGIES:
        for coin in COINS:
            key = _book_key(slug, coin)
            v1_book = (v1.get("books") or {}).get(key)
            if v1_book is None:
                book = new_book(slug, coin)
            else:
                book = {
                    "strategy": slug,
                    "coin": coin,
                    "equity": float(v1_book.get("equity", START_EQUITY)),
                    "last_processed_t": v1_book.get("last_processed_t"),
                    "position": copy.deepcopy(v1_book.get("position")),
                    "pending_entry": copy.deepcopy(v1_book.get("pending_entry")),
                    "pending_exit": copy.deepcopy(v1_book.get("pending_exit")),
                    "stats": dict(v1_book.get("stats") or _zero_stats()),
                    "fills": copy.deepcopy(v1_book.get("fills") or []),
                }
                if book["last_processed_t"] is not None:
                    watermarks.append(int(book["last_processed_t"]))
            state["books"][key] = book
    if watermarks:
        state["seed_last_processed_t"] = max(watermarks)
    return state


def load_state(path: str | Path) -> dict:
    """Read a v2 state file; a missing file seeds from v1."""
    path = Path(path)
    if not path.exists():
        return seed_state()
    with open(path, "r", encoding="utf-8") as fh:
        state = json.load(fh)
    if state.get("schema_version") != STATE_SCHEMA_VERSION:
        raise ValueError(
            f"state {path} schema_version "
            f"{state.get('schema_version')} != {STATE_SCHEMA_VERSION}")
    if state.get("fill_model") != FILL_MODEL:
        raise ValueError(
            f"state {path} fill_model {state.get('fill_model')!r} "
            f"!= {FILL_MODEL!r}")
    return state


def save_state(path: str | Path, state: dict) -> None:
    """Write the state file (sorted keys, so a no-op run that is
    saved anyway still produces identical bytes)."""
    path = Path(path)
    parent = path.parent
    if str(parent):
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, sort_keys=True)
        fh.write("\n")


def _fill_key(fill: dict) -> str:
    return f"{fill['strategy']}|{fill['coin']}|{fill['entry_t']}"


def _resolve_indices(book: dict, t_to_idx: dict[int, int]) -> None:
    """Re-derive stored bar indices from timestamps in this frame.

    Frames are deterministic (same cache, same dedup/sort), so an
    index stored by a previous run resolves to the same bar; the
    timestamp is the authority and the index is re-derived from
    it, so a cache rebuild can never silently shift a position.
    """
    def _idx(stored_idx, t_ms, what: str) -> int:
        if t_ms is None:
            return stored_idx
        idx = t_to_idx.get(int(t_ms))
        if idx is None:
            raise ValueError(
                f"state references {what} t={t_ms}, not in the candle cache")
        return int(idx)

    pos = book.get("position")
    if pos is not None:
        pos["entry_idx"] = _idx(pos.get("entry_idx"), pos.get("entry_t"), "position entry")
        if pos.get("exit_first_request_t") is not None:
            pos["exit_first_request_idx"] = _idx(
                pos.get("exit_first_request_idx"),
                pos.get("exit_first_request_t"), "exit request")
    pe = book.get("pending_entry")
    if pe is not None:
        pe["post_idx"] = _idx(pe.get("post_idx"), pe.get("post_t"), "pending entry")
    px = book.get("pending_exit")
    if px is not None:
        px["post_idx"] = _idx(px.get("post_idx"), px.get("post_t"), "pending exit")


def run_oos_step(state: dict, oos_start_ms: int = OOS_START_MS,
                 as_of: str = "", coins=COINS,
                 data_dir: str | Path = DATA_DIR) -> dict:
    """Process fresh bars (t > each book's watermark) into the state.

    One book per (strategy, coin). A resumed book continues from
    its stored position / pending orders / equity. Returns a run
    summary (per-book bars processed, fills added, open positions)
    and ``changed`` — False when no book had a new bar, in which
    case the caller should NOT rewrite the state file.
    """
    per_book = {}
    changed = False
    total_bars = 0
    total_fills = 0
    for slug, spec in STRATEGIES.items():
        risk = with_costs(spec["risk"], COST_MODEL)
        for coin in coins:
            key = _book_key(slug, coin)
            book = state["books"].get(key)
            if book is None:
                book = new_book(slug, coin)
                state["books"][key] = book
            df = prepare_frame(coin, slug, data_dir=data_dir)
            t_arr = df["t"].to_numpy(dtype=np.int64)
            t_to_idx = {int(tv): i for i, tv in enumerate(t_arr)}
            _resolve_indices(book, t_to_idx)
            if book["last_processed_t"] is None:
                idx = np.searchsorted(t_arr, oos_start_ms, side="left")
            else:
                idx = np.searchsorted(t_arr, int(book["last_processed_t"]) + 1, side="left")
            if idx >= len(df):
                per_book[key] = {"bars": 0, "fills_added": 0,
                                 "open_position": None,
                                 "stats": dict(book["stats"]),
                                 "equity": float(book["equity"]),
                                 "last_processed_t": book["last_processed_t"]}
                continue
            res = replay_coin_alo_strict(df, risk, coin, slug, start_idx=int(idx),
                                         warmup=spec["warmup"],
                                         start_equity=START_EQUITY,
                                         book=book, as_of=as_of)
            seen = {_fill_key(f) for f in book["fills"]}
            added = 0
            for fill in res["fills"]:
                if _fill_key(fill) in seen:
                    continue
                book["fills"].append(fill)
                seen.add(_fill_key(fill))
                added += 1
            book["fills"].sort(key=lambda f: (f["entry_t"], f["strategy"], f["coin"]))
            book["equity"] = float(res["equity_end"])
            book["position"] = res["position"]
            book["pending_entry"] = res["pending_entry"]
            book["pending_exit"] = res["pending_exit"]
            book["stats"] = res["stats"]
            book["last_processed_t"] = int(res["window_end_t"])
            changed = True
            total_bars += int(res["bars_replayed"])
            total_fills += added
            per_book[key] = {"bars": int(res["bars_replayed"]),
                             "fills_added": added,
                             "open_position": res["open_position"],
                             "stats": dict(res["stats"]),
                             "equity": float(res["equity_end"]),
                             "last_processed_t": int(res["window_end_t"])}
    # Open positions are read from the STATE (all books), not just
    # the books this run processed: a no-op run still holds the
    # positions opened by earlier runs.
    open_positions = []
    for key in sorted(state["books"]):
        b = state["books"][key]
        if b.get("position") is not None:
            open_positions.append({"strategy": b["strategy"], "coin": b["coin"],
                                   **copy.deepcopy(b["position"])})
    summary = {
        "as_of": as_of,
        "oos_start": _ts_iso(int(oos_start_ms)),
        "fill_model": FILL_MODEL,
        "changed": bool(changed),
        "bars_processed": total_bars,
        "fills_added": total_fills,
        "per_book": per_book,
        "open_positions": open_positions,
    }
    if changed:
        state["runs"].append({
            "as_of": as_of,
            "bars_processed": total_bars,
            "fills_added": total_fills,
            "books": {k: {"bars": v["bars"], "fills_added": v["fills_added"]}
                      for k, v in per_book.items() if v["bars"] > 0},
        })
        state["last_updated"] = _ts_iso(
            int(datetime.now(timezone.utc).timestamp() * 1000))
    return summary


def state_totals(state: dict) -> dict:
    """Aggregate the whole state file: fills, net, per-book equity."""
    fills = [f for b in state["books"].values() for f in b["fills"]]
    by_strategy: dict[str, dict] = {}
    for slug in STRATEGIES:
        sf = [f for f in fills if f["strategy"] == slug]
        by_strategy[slug] = summarize_fills(sf)
    combined = summarize_fills(fills)
    return {
        "fills": len(fills),
        "combined": combined,
        "by_strategy": by_strategy,
        "books": {k: {"equity": float(b["equity"]),
                      "fills": len(b["fills"]),
                      "stats": dict(b["stats"]),
                      "last_processed_t": b["last_processed_t"],
                      "has_position": b["position"] is not None,
                      "has_pending_entry": b["pending_entry"] is not None,
                      "has_pending_exit": b["pending_exit"] is not None}
                  for k, b in state["books"].items()},
    }
