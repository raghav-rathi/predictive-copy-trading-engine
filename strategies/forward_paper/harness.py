"""Forward-paper replay engine + JSON ledger writer.

Replays the two graduated registry winners
(``day_of_week_effect``, ``hammer``) bar-by-bar on fresh 1h bars
from the local candle cache, under the maker-with-adverse-
selection-haircut cost model (9bp round trip — see
``strategies/execution_ab/cost_models.py``), and appends each
completed paper fill to a JSON ledger.

Execution model — identical to the house backtest harness
(``strategies/backtest.py run_backtest``), so a forward week is
directly comparable to the batch-57 A/B numbers:

* a signal on bar i executes at bar i+1's open;
* risk exits (2xATR hard stop, 3xATR chandelier trail, max hold,
  the strategy's own signal exit) are checked intrabar against
  bar i's high/low and take priority over signal exits;
* one position at a time per (strategy, coin); flat between trades;
* sizing: risk ``risk_frac`` of equity per trade on the hard-stop
  distance, notional capped at ``max_leverage`` x equity;
* costs: ``(fee_rate + slippage_rate)`` per side on entry +
  exit notionals — the haircut model charges 0.015% fee +
  0.03% slippage per side, i.e. 9bp round trip;
* funding OFF (same as every batch 11-57 record).

No-lookahead structure: indicators and signals are computed once
on the full frame (warmup bars included) by the strategies' own
causal functions, then the replay loop at bar ``i`` reads ONLY
signal columns at ``i-1`` and prices at ``i``. A signal can
therefore never use a future bar. ``test_forward_paper.py``
proves this with a prefix-consistency test: replaying a truncated
frame yields exactly the closed trades of the full replay whose
exit falls inside the truncation.

Paper only. Nothing here touches live execution.
"""

from __future__ import annotations

import json
import math
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from strategies import base as B
from strategies.cascade_standaside import signals as casc_sig
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import risk as dowe_risk
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.execution_ab.cost_models import MAKER_HAIRCUT, with_costs
from strategies.hammer import indicators as ham_ind
from strategies.hammer import risk as ham_risk
from strategies.hammer import signals as ham_sig

#: The graduation cost model: maker 0.015%/side + 3bp/side
#: adverse-selection haircut = 9bp round trip.
COST_MODEL = MAKER_HAIRCUT

COINS = ["BTC", "ETH", "HYPE"]
START_EQUITY = 10_000.0
HOUR_MS = 3_600_000

#: slug -> (indicators fn, signals fn, risk module). Signal logic is
#: imported from the strategies themselves, never re-implemented.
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

#: Minimum warmup bars before the trade window so EMA(50)/ATR(14)
#: are warm. The loop starts flat at the window; these bars only
#: feed indicators.
MIN_WARMUP_BARS = 60


def load_coin(coin: str, start_ms: int, end_ms: int,
              data_dir: str = "data/candles") -> pd.DataFrame:
    """Load one coin's 1h candles from the local cache, windowed.

    ``start_ms`` inclusive, ``end_ms`` inclusive (unlike the batch
    runners' half-open windows — the forward window ends at the
    last available bar, which IS the window end).
    """
    path = os.path.join(data_dir, f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= start_ms) & (df["t"] <= end_ms)].reset_index(drop=True)
    return df


def prepare_frame(coin: str, slug: str, cascade: bool,
                  start_ms: int, end_ms: int,
                  data_dir: str = "data/candles") -> pd.DataFrame:
    """Load a coin and build its full indicator+signal stack.

    With ``cascade=True`` the cascade_standaside overlay is applied
    on top of the underlying strategy (imported, not copied): new
    entries are vetoed for 6 bars after a cascade bar; exits are
    unchanged. Indicators are computed over the whole frame
    (warmup bars included) so they are warm at the window start.
    """
    df = load_coin(coin, start_ms, end_ms, data_dir=data_dir)
    if cascade:
        df = casc_sig.add_signals(df, underlying=slug)
    else:
        spec = STRATEGIES[slug]
        df = spec["signals"](spec["indicators"](df))
    return df


def _ts_iso(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def replay_coin(df: pd.DataFrame, risk, coin: str, slug: str,
                start_idx: int, as_of: str, cascade: bool,
                start_equity: float = START_EQUITY) -> dict:
    """Replay one (strategy, coin) bar-by-bar from ``start_idx``.

    ``df`` is the full prepared frame (warmup + window); the loop
    starts flat at ``start_idx`` (the first window bar) and only
    reads signal columns at ``i-1`` and prices at ``i`` — no
    lookahead. Returns fills (closed round trips only), the equity
    curve over the replayed bars, the still-open position if any,
    and the bar count.
    """
    o = df["o"].to_numpy(dtype=float)
    h = df["h"].to_numpy(dtype=float)
    l = df["l"].to_numpy(dtype=float)
    c = df["c"].to_numpy(dtype=float)
    t = df["t"].to_numpy(dtype=np.int64)
    n = len(df)

    def _col(name: str) -> np.ndarray:
        if name in df.columns:
            return df[name].fillna(False).to_numpy(dtype=bool)
        return np.zeros(n, dtype=bool)

    le = _col("long_entry")
    se = _col("short_entry")
    lx = _col("long_exit")
    sx = _col("short_exit")
    a = B.atr(df["h"], df["l"], df["c"], risk.atr_window).to_numpy(dtype=float)

    equity = float(start_equity)
    eq_curve = np.full(n, np.nan)
    pos = None
    fills: list[dict] = []

    for i in range(start_idx, n):
        # 1) risk exits, checked intrabar against bar i's high/low.
        if pos is not None:
            side = pos["side"]
            exit_px = None
            reason = None
            if side == "long":
                if l[i] <= pos["stop"]:
                    exit_px = min(pos["stop"], o[i])
                    reason = "stop"
                elif pos["target"] is not None and h[i] >= pos["target"]:
                    exit_px = max(pos["target"], o[i])
                    reason = "target"
                else:
                    if risk.trail_atr_mult:
                        pos["peak"] = max(pos["peak"], h[i])
                        trail = pos["peak"] - risk.trail_atr_mult * pos["atr_v"]
                        pos["stop"] = max(pos["stop"], trail)
            else:
                if h[i] >= pos["stop"]:
                    exit_px = max(pos["stop"], o[i])
                    reason = "stop"
                elif pos["target"] is not None and l[i] <= pos["target"]:
                    exit_px = min(pos["target"], o[i])
                    reason = "target"
                else:
                    if risk.trail_atr_mult:
                        pos["peak"] = min(pos["peak"], l[i])
                        trail = pos["peak"] + risk.trail_atr_mult * pos["atr_v"]
                        pos["stop"] = min(pos["stop"], trail)
            if exit_px is None and risk.max_hold_bars and i - pos["entry_bar"] >= risk.max_hold_bars:
                exit_px = o[i]
                reason = "max_hold"
            if exit_px is None and i > 0:
                if (side == "long" and lx[i - 1]) or (side == "short" and sx[i - 1]):
                    exit_px = o[i]
                    reason = "signal"
            if exit_px is not None:
                qty = pos["qty"]
                gross = ((exit_px - pos["entry"]) * qty if side == "long"
                         else (pos["entry"] - exit_px) * qty)
                notional = pos["entry"] * qty
                fees = (risk.fee_rate + risk.slippage_rate) * (notional + exit_px * qty)
                net = gross - fees
                equity += net
                fills.append({
                    "date": _ts_iso(int(t[pos["entry_bar"]]))[:10],
                    "entry_ts": _ts_iso(int(t[pos["entry_bar"]])),
                    "exit_ts": _ts_iso(int(t[i])),
                    "entry_t": int(t[pos["entry_bar"]]),
                    "exit_t": int(t[i]),
                    "coin": coin,
                    "strategy": slug,
                    "side": side,
                    "entry_price": float(pos["entry"]),
                    "exit_price": float(exit_px),
                    "qty": float(qty),
                    "bars_held": int(i - pos["entry_bar"]),
                    "gross_pnl_usd": float(gross),
                    "fees_usd": float(fees),
                    "net_pnl_usd": float(net),
                    "exit_reason": reason,
                    "cost_model": COST_MODEL.name,
                    "round_trip_bp": float(COST_MODEL.round_trip_bp),
                    "cascade": bool(cascade),
                    "as_of": as_of,
                })
                pos = None

        # 2) entries on the previous bar's signal, at this bar's open.
        if pos is None and i > 0:
            sig_long = bool(le[i - 1]) and risk.allow_longs
            sig_short = bool(se[i - 1]) and risk.allow_shorts
            if sig_long or sig_short:
                side = "long" if sig_long else "short"
                entry = o[i]
                atr_v = a[i - 1]
                if not pd.isna(atr_v) and atr_v > 0 and np.isfinite(atr_v):
                    stop_dist = risk.stop_atr_mult * atr_v
                    risk_usd = equity * risk.risk_frac
                    notional = min(risk_usd / (stop_dist / entry),
                                   equity * risk.max_leverage)
                    qty = notional / entry
                    if qty > 0:
                        stop = entry - stop_dist if side == "long" else entry + stop_dist
                        target = None
                        if risk.target_atr_mult:
                            target = (entry + risk.target_atr_mult * atr_v
                                      if side == "long"
                                      else entry - risk.target_atr_mult * atr_v)
                        pos = {
                            "side": side,
                            "qty": qty,
                            "entry": entry,
                            "stop": stop,
                            "target": target,
                            "entry_bar": i,
                            "atr_v": atr_v,
                            "peak": h[i] if side == "long" else l[i],
                        }

        # 3) mark equity at the close.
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
            "entry_ts": _ts_iso(int(t[pos["entry_bar"]])),
            "entry_t": int(t[pos["entry_bar"]]),
            "bars_held": int(n - 1 - pos["entry_bar"]),
            "stop": float(pos["stop"]),
            "mark_to_market_usd": float(eq_curve[n - 1] - equity),
            "as_of": as_of,
        }

    eq_s = pd.Series(eq_curve[start_idx:], index=t[start_idx:])
    eq_s = eq_s.ffill().fillna(float(start_equity))
    return {
        "fills": fills,
        "equity": eq_s,
        "open_position": open_position,
        "bars_replayed": int(n - start_idx),
        "window_start_t": int(t[start_idx]) if n > start_idx else None,
        "window_end_t": int(t[n - 1]) if n else None,
    }


def summarize_fills(fills: list[dict], equity_curve: pd.Series | None = None) -> dict:
    """Aggregate a fill list: trades, win rate, net/gross/fees, PF, expectancy."""
    n = len(fills)
    if n == 0:
        out = {
            "trades": 0,
            "win_rate": 0.0,
            "net_pnl_usd": 0.0,
            "gross_pnl_usd": 0.0,
            "total_fees_usd": 0.0,
            "profit_factor": 0.0,
            "expectancy_usd": 0.0,
        }
    else:
        net = np.array([f["net_pnl_usd"] for f in fills], dtype=float)
        gross = np.array([f["gross_pnl_usd"] for f in fills], dtype=float)
        fees = np.array([f["fees_usd"] for f in fills], dtype=float)
        wins = net[net > 0]
        gross_win = float(wins.sum())
        gross_loss = float(-net[net <= 0].sum())
        pf = gross_win / gross_loss if gross_loss > 0 else (
            float("inf") if gross_win > 0 else 0.0)
        out = {
            "trades": n,
            "win_rate": float(len(wins) / n),
            "net_pnl_usd": float(net.sum()),
            "gross_pnl_usd": float(gross.sum()),
            "total_fees_usd": float(fees.sum()),
            "profit_factor": float(pf),
            "expectancy_usd": float(net.mean()),
        }
    if equity_curve is not None and len(equity_curve) > 1:
        rets = equity_curve.pct_change().fillna(0)
        sharpe = (float(rets.mean() / rets.std() * math.sqrt(8760))
                  if rets.std() > 0 else 0.0)
        dd = (equity_curve - equity_curve.cummax()) / equity_curve.cummax()
        out["sharpe"] = sharpe
        out["max_dd_pct"] = float(dd.min() * 100)
        out["end_equity"] = float(equity_curve.iloc[-1])
    else:
        out["sharpe"] = 0.0
        out["max_dd_pct"] = 0.0
        out["end_equity"] = float(equity_curve.iloc[-1]) if (
            equity_curve is not None and len(equity_curve)) else 0.0
    return out


def replay_strategy(slug: str, coins=COINS, window_start_ms: int = 0,
                    window_end_ms: int = 0, warmup_start_ms: int = 0,
                    cascade: bool = False, as_of: str = "",
                    start_equity: float = START_EQUITY,
                    data_dir: str = "data/candles") -> dict:
    """Replay one strategy across coins for one forward window.

    Frames are loaded from ``warmup_start_ms`` (indicators warm up
    on those bars) and the replay starts flat at the first bar
    ``>= window_start_ms``. Returns per-coin results plus a
    combined summary over a $10k-per-coin book.
    """
    risk = with_costs(STRATEGIES[slug]["risk"], COST_MODEL)
    per_coin = {}
    all_fills: list[dict] = []
    curves = []
    open_positions = []
    bars = 0
    for coin in coins:
        df = prepare_frame(coin, slug, cascade, warmup_start_ms,
                           window_end_ms, data_dir=data_dir)
        idx = df.index[df["t"] >= window_start_ms]
        if len(idx) == 0:
            raise ValueError(
                f"{coin}: no bars at or after window start "
                f"{window_start_ms} (data ends {int(df['t'].iloc[-1]) if len(df) else 'empty'})")
        start_idx = int(idx[0])
        if start_idx < MIN_WARMUP_BARS:
            print(f"WARNING {coin}/{slug}: only {start_idx} warmup bars "
                  f"before the window (want >= {MIN_WARMUP_BARS}); "
                  "EMA(50)/ATR(14) may be cold at the window start.")
        res = replay_coin(df, risk, coin, slug, start_idx, as_of, cascade,
                          start_equity=start_equity)
        per_coin[coin] = {
            "fills": res["fills"],
            "bars_replayed": res["bars_replayed"],
            "open_position": res["open_position"],
            "summary": summarize_fills(res["fills"], res["equity"]),
        }
        all_fills.extend(res["fills"])
        curves.append(res["equity"])
        bars += res["bars_replayed"]
        if res["open_position"] is not None:
            open_positions.append(res["open_position"])
    # Combined $10k-per-coin curve: union of timestamps, ffill.
    union = sorted(set().union(*[set(c.index) for c in curves])) if curves else []
    summed = pd.Series(0.0, index=union, dtype=float)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(float(start_equity))
    combined = summarize_fills(all_fills, summed if len(summed) else None)
    return {
        "strategy": slug,
        "cascade": bool(cascade),
        "cost_model": COST_MODEL.name,
        "round_trip_bp": float(COST_MODEL.round_trip_bp),
        "per_coin": per_coin,
        "fills": all_fills,
        "combined": combined,
        "equity_curve": summed,
        "open_positions": open_positions,
        "bars_replayed": bars,
    }


def run_window(as_of: str, window_days: int = 7,
               warmup_from: str = "2026-11-01", cascade: bool = False,
               coins=COINS, start_equity: float = START_EQUITY,
               data_dir: str = "data/candles") -> dict:
    """Replay both graduated strategies for the window ending ``as_of``.

    Window: ``[as_of - (window_days-1) days 00:00 UTC,
    as_of 23:00 UTC]`` (capped at the last cached bar). Warmup bars
    run from ``warmup_from`` 00:00 UTC. Returns per-strategy results
    plus a grand combined summary ($10k per strategy per coin).
    """
    as_of_dt = datetime.strptime(as_of, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    warm_dt = datetime.strptime(warmup_from, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    window_start_ms = int((as_of_dt.timestamp() - (window_days - 1) * 86400) * 1000)
    window_end_ms = int((as_of_dt.timestamp() + 23 * 3600) * 1000)
    warmup_start_ms = int(warm_dt.timestamp() * 1000)
    results = {}
    all_fills: list[dict] = []
    curves = []
    for slug in STRATEGIES:
        res = replay_strategy(slug, coins=coins, window_start_ms=window_start_ms,
                              window_end_ms=window_end_ms,
                              warmup_start_ms=warmup_start_ms,
                              cascade=cascade, as_of=as_of,
                              start_equity=start_equity, data_dir=data_dir)
        results[slug] = res
        all_fills.extend(res["fills"])
        curves.append(res["equity_curve"])
    # Grand combined curve: sum the per-strategy $30k curves.
    union = sorted(set().union(*[set(c.index) for c in curves])) if curves else []
    grand = pd.Series(0.0, index=union, dtype=float)
    for c in curves:
        grand = grand + c.reindex(union).ffill().fillna(
            float(start_equity * len(coins)))
    combined = summarize_fills(all_fills, grand if len(grand) else None)
    combined["start_equity"] = float(start_equity * len(coins) * len(STRATEGIES))
    combined["end_equity"] = float(
        combined["start_equity"] + combined["net_pnl_usd"])
    return {
        "as_of": as_of,
        "window_days": window_days,
        "window_start": _ts_iso(window_start_ms),
        "window_end_requested": _ts_iso(window_end_ms),
        "warmup_from": warmup_from,
        "cascade": bool(cascade),
        "cost_model": COST_MODEL.name,
        "round_trip_bp": float(COST_MODEL.round_trip_bp),
        "strategies": results,
        "fills": all_fills,
        "combined": combined,
        "open_positions": [p for r in results.values() for p in r["open_positions"]],
        "bars_replayed": sum(r["bars_replayed"] for r in results.values()),
    }


# ---------------------------------------------------------------------------
# JSON ledger
# ---------------------------------------------------------------------------

def _fill_key(fill: dict) -> str:
    return f"{fill['strategy']}|{fill['coin']}|{fill['entry_t']}"


def read_ledger(path: str) -> list[dict]:
    """Read the fills ledger (a JSON list); missing file -> []."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError(f"ledger {path} is not a JSON list")
    return data


def append_fills(path: str, fills: list[dict]) -> dict:
    """Append fills to the JSON ledger, skipping duplicates.

    Dedup key is strategy|coin|entry_t — re-running the same
    window is idempotent. Returns {"added": n, "skipped": m,
    "total": k}.
    """
    existing = read_ledger(path)
    seen = {_fill_key(f) for f in existing}
    added = 0
    for fill in fills:
        key = _fill_key(fill)
        if key in seen:
            continue
        existing.append(fill)
        seen.add(key)
        added += 1
    existing.sort(key=lambda f: (f["entry_t"], f["strategy"], f["coin"]))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(existing, fh, indent=2)
    return {"added": added, "skipped": len(fills) - added, "total": len(existing)}
