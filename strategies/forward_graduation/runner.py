"""Maker-execution paper runner for the graduated registry winners.

Graduates ``day_of_week_effect`` + ``hammer`` (batch 57, execution
A/B) from *assumed* maker fills to *simulated* maker fills. The
forward-paper harness (``strategies/forward_paper``) charges the
9bp maker-haircut cost model but still executes every signal at
the next bar's open, guaranteed — a taker assumption. This runner
replaces that guarantee with the ALO fill simulation in
``maker_fill.py``:

* Entries: a signal on bar ``i`` posts a limit order at
  ``close[i]``. It fills only if some bar in ``i+1 .. i+6``
  trades through that price (long: low <= limit; short: high >=
  limit), at the limit price. No fill in 6 bars -> the order is
  cancelled and the signal is consumed (no trade).
* Exits: a stop / target / trail / max-hold / signal exit
  detected at bar ``i``'s close posts a limit at ``close[i]``
  with the same 6-bar window. A cancelled exit is re-posted at
  the next bar's close (the exit stays latched — a stop that
  fired stays fired) until it fills. The fill price is the limit,
  so a stop exit in a fast move fills *worse* than the stop:
  that slippage is the honest cost of refusing to cross the
  spread, and it is reported, not hidden.
* Sizing, stops, trails, max hold and the 9bp haircut cost model
  are identical to the house harness and to forward_paper — only
  the fill is stricter. Every other rule is imported, not
  re-implemented: signal/indicator/risk modules from the two
  strategies, ``MAKER_HAIRCUT`` from ``execution_ab.cost_models``,
  ``summarize_fills`` from ``forward_paper.harness``.

Two modes:

* ``replicate_window`` — re-runs both strategies on a fixed
  window under the house harness + haircut model (the batch-57
  methodology, for a like-for-like graduation check) AND under
  the ALO runner on the same window (the stricter view). Used
  for the batch-59 replication check.
* ``run_oos_step`` — the daily forward run. A JSON state file
  (``paper_state.json``) holds one book per (strategy, coin):
  equity, open position, pending orders, stats, fills, and a
  ``last_processed_t`` watermark. Each run processes only bars
  newer than the watermark, so re-running on the same bars
  changes nothing (idempotent), and a run can resume mid-
  position or mid-order across days.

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
from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import risk as dowe_risk
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.execution_ab.cost_models import MAKER_HAIRCUT, with_costs
from strategies.forward_paper.harness import summarize_fills
from strategies.hammer import indicators as ham_ind
from strategies.hammer import risk as ham_risk
from strategies.hammer import signals as ham_sig

from .maker_fill import (
    COST_MODEL,
    MAX_FILL_BARS,
    ROUND_TRIP_BP,
    gross_pnl_usd,
    round_trip_fees_usd,
    trades_through,
)

#: Repo-root data dir, resolved from this file (never from CWD).
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "candles"

COINS = ["BTC", "ETH", "HYPE"]
START_EQUITY = 10_000.0
HOUR_MS = 3_600_000

#: Batch-59 replication window: 2026-03-14 22:00 UTC ->
#: 2026-12-08 14:00 UTC (exclusive).
REPLICATE_START_MS = 1773525600000
REPLICATE_END_MS = 1796738400000

#: First genuinely out-of-sample slice: fresh bars from
#: 2026-12-07 14:00 UTC onward. The batch-58 forward-paper
#: replay overlapped the selection window; this slice does not.
OOS_START_MS = 1796652000000
OOS_START_ISO = "2026-12-07T14:00:00Z"

#: slug -> (indicators fn, signals fn, risk module). Signal logic
#: is imported from the strategies themselves, never copied.
STRATEGIES = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators,
        "signals": dowe_sig.add_signals,
        "risk": dowe_risk.RISK,
        "warmup": dowe_risk.WARMUP,
    },
    "hammer": {
        "indicators": ham_ind.add_indicators,
        "signals": ham_sig.add_signals,
        "risk": ham_risk.RISK,
        "warmup": ham_risk.WARMUP,
    },
}

STATE_SCHEMA_VERSION = 1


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


def load_coin(coin: str, start_ms: int | None = None,
              end_ms: int | None = None,
              data_dir: str | Path = DATA_DIR) -> pd.DataFrame:
    """Load one coin's 1h candles from the local cache.

    ``start_ms`` inclusive / ``end_ms`` exclusive when given
    (half-open, like the batch runners); no bounds loads the
    whole cache.
    """
    path = Path(data_dir) / f"{coin}_1h.csv"
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    if start_ms is not None:
        df = df[df["t"] >= start_ms]
    if end_ms is not None:
        df = df[df["t"] < end_ms]
    return df.reset_index(drop=True)


def prepare_frame(coin: str, slug: str,
                  start_ms: int | None = None, end_ms: int | None = None,
                  data_dir: str | Path = DATA_DIR) -> pd.DataFrame:
    """Load a coin and build its full indicator+signal stack."""
    df = load_coin(coin, start_ms=start_ms, end_ms=end_ms, data_dir=data_dir)
    spec = STRATEGIES[slug]
    return spec["signals"](spec["indicators"](df))


# ---------------------------------------------------------------------------
# ALO replay engine
# ---------------------------------------------------------------------------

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


def replay_coin_alo(df: pd.DataFrame, risk, coin: str, slug: str,
                    start_idx: int, warmup: int = 0,
                    start_equity: float = START_EQUITY,
                    book: dict | None = None,
                    as_of: str = "") -> dict:
    """Replay one (strategy, coin) bar-by-bar with ALO fills.

    ``df`` is the full prepared frame (warmup bars included); the
    loop starts at ``start_idx`` and reads only data at or before
    each bar — no lookahead. ``book`` (optional) is a state-file
    book dict to resume from: equity, open position, pending
    orders and stats are restored from it, and the returned dict
    carries the updated book. With ``book=None`` the replay starts
    flat with ``start_equity``.

    Returns fills (closed round trips only, this call), the equity
    curve over the replayed bars, the still-open position, pending
    orders, per-book stats, and bar counts.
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
        # 1) pending EXIT fill check (bar i trades through the exit limit?).
        if pos is not None and pend_exit is not None:
            exit_side = "short" if pos["side"] == "long" else "long"
            if trades_through(exit_side, pend_exit["limit"], h[i], l[i]):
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
                    "execution": "maker_alo",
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
        #    Same trigger rules as the house harness (hard stop,
        #    target, chandelier trail, max hold, signal exit), but
        #    decided at bar i's close and posted as a limit at
        #    close[i] instead of executing at bar i's open.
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

        # 3) pending ENTRY fill check (bar i trades through the limit?).
        if pos is None and pend_entry is not None:
            if trades_through(pend_entry["side"], pend_entry["limit"], h[i], l[i]):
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
        #    The earliest fill is bar i+1, same as the house
        #    harness's earliest execution bar.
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
# Replication (batch-59 window, house harness vs ALO runner)
# ---------------------------------------------------------------------------

def _combine_house(results: dict, coins, load_fn) -> dict:
    """Combine per-coin house-harness results (ab.combine_results logic).

    Sums the per-coin $10k equity curves (union of timestamps,
    forward-filled, leading gaps at $10k) and aggregates trades.
    """
    curves = []
    for coin in coins:
        eq = results[coin].equity.copy()
        eq.index = load_fn(coin)["t"].to_numpy()
        curves.append(eq)
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(START_EQUITY)
    rets = summed.pct_change().fillna(0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(8760)) if rets.std() > 0 else 0.0
    dd = (summed - summed.cummax()) / summed.cummax()
    trades = pd.concat([results[c].trades for c in coins], ignore_index=True)
    if "net_pnl" not in trades.columns:
        trades = pd.DataFrame({"net_pnl": pd.Series(dtype=float),
                               "gross_pnl": pd.Series(dtype=float),
                               "fees_usd": pd.Series(dtype=float)})
    wins = trades[trades["net_pnl"] > 0]
    gross_win = wins["net_pnl"].sum()
    gross_loss = -trades[trades["net_pnl"] <= 0]["net_pnl"].sum()
    n = len(trades)
    pf = gross_win / gross_loss if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0)
    return {
        "trades": n,
        "win_rate": float(len(wins) / n) if n else 0.0,
        "net_pnl_usd": float(trades["net_pnl"].sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "sharpe": sharpe,
        "max_dd_pct": float(dd.min() * 100),
        "expectancy_usd": float(trades["net_pnl"].mean()) if n else 0.0,
        "profit_factor": pf,
        "end_equity": float(summed.iloc[-1]),
    }


def replicate_window(start_ms: int = REPLICATE_START_MS,
                     end_ms: int = REPLICATE_END_MS,
                     coins=COINS,
                     data_dir: str | Path = DATA_DIR) -> dict:
    """Re-run both graduated strategies on [start_ms, end_ms).

    Two views per strategy, same window, same 9bp maker-haircut
    cost model:

    * ``house`` — the batch-57 methodology: house harness
      (``strategies.backtest.run_backtest``), next-bar-open
      execution, haircut costs via ``with_costs``. Like-for-like
      against batch 57's +$6,667 / +$3,712.
    * ``alo`` — this package's runner: limit orders at the signal
      bar's close, fill only on a trade-through within 6 bars.
      The stricter, maker-realistic view.
    """
    out = {"window_start_ms": int(start_ms), "window_end_ms": int(end_ms),
           "window_start": _ts_iso(int(start_ms)), "window_end": _ts_iso(int(end_ms)),
           "cost_model": COST_MODEL.name, "round_trip_bp": ROUND_TRIP_BP,
           "strategies": {}}
    for slug, spec in STRATEGIES.items():
        risk = with_costs(spec["risk"], COST_MODEL)
        house_results = {}
        house_per_coin = {}
        alo_per_coin = {}
        alo_fills = []
        alo_curves = []
        for coin in coins:
            df = prepare_frame(coin, slug, start_ms=start_ms, end_ms=end_ms,
                               data_dir=data_dir)
            res = run_backtest(df, risk, coin=coin, interval="1h",
                               warmup=spec["warmup"], use_funding=False)
            house_results[coin] = res
            m = res.metrics()
            house_per_coin[coin] = {
                "bars": len(df),
                "trades": int(m["trades"]),
                "win_rate": m["win_rate"],
                "net_pnl_usd": m["net_pnl_usd"],
                "gross_pnl_usd": float(res.trades["gross_pnl"].sum()) if len(res.trades) else 0.0,
                "total_fees_usd": m["total_fees_usd"],
                "sharpe": m["sharpe"],
                "max_dd_pct": m["max_dd_pct"],
                "profit_factor": m["profit_factor"],
            }
            alo = replay_coin_alo(df, risk, coin, slug, start_idx=0,
                                  warmup=spec["warmup"],
                                  start_equity=START_EQUITY)
            alo_per_coin[coin] = {
                "bars": len(df),
                "summary": summarize_fills(alo["fills"], alo["equity"]),
                "stats": alo["stats"],
                "open_position": alo["open_position"],
            }
            alo_fills.extend(alo["fills"])
            alo_curves.append(alo["equity"])
        house_combined = _combine_house(
            house_results, coins,
            lambda c: load_coin(c, start_ms=start_ms, end_ms=end_ms, data_dir=data_dir))
        union = sorted(set().union(*[set(c.index) for c in alo_curves])) if alo_curves else []
        summed = pd.Series(0.0, index=union, dtype=float)
        for c in alo_curves:
            summed = summed + c.reindex(union).ffill().fillna(float(START_EQUITY))
        alo_combined = summarize_fills(alo_fills, summed if len(summed) else None)
        out["strategies"][slug] = {
            "house": {"per_coin": house_per_coin, "combined": house_combined},
            "alo": {"per_coin": alo_per_coin, "combined": alo_combined,
                    "fills": alo_fills},
        }
    return out


# ---------------------------------------------------------------------------
# Daily OOS state file (paper_state.json)
# ---------------------------------------------------------------------------

def _book_key(slug: str, coin: str) -> str:
    return f"{slug}|{coin}"


def new_state(oos_start_ms: int = OOS_START_MS) -> dict:
    return {
        "schema_version": STATE_SCHEMA_VERSION,
        "book": "forward_graduation",
        "cost_model": COST_MODEL.name,
        "round_trip_bp": ROUND_TRIP_BP,
        "fill_window_bars": MAX_FILL_BARS,
        "execution": "maker_alo",
        "oos_start": _ts_iso(int(oos_start_ms)),
        "oos_start_ms": int(oos_start_ms),
        "start_equity_per_book": START_EQUITY,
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


def load_state(path: str | Path) -> dict:
    """Read the state file; a missing file starts a fresh book."""
    path = Path(path)
    if not path.exists():
        return new_state()
    with open(path, "r", encoding="utf-8") as fh:
        state = json.load(fh)
    if state.get("schema_version") != STATE_SCHEMA_VERSION:
        raise ValueError(
            f"state {path} schema_version "
            f"{state.get('schema_version')} != {STATE_SCHEMA_VERSION}")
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

    One book per (strategy, coin). A fresh book starts flat at
    the first bar >= ``oos_start_ms`` with indicators warmed on
    the full cache. A resumed book continues from its stored
    position / pending orders / equity. Returns a run summary
    (per-book bars processed, fills added, open positions) and
    ``changed`` — False when no book had a new bar, in which case
    the caller should NOT rewrite the state file.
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
            res = replay_coin_alo(df, risk, coin, slug, start_idx=int(idx),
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
