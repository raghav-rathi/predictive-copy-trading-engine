"""Maker-pullback backtest engine: limit-order simulation.

A self-contained event loop (the shared harness cannot model limit
fills — it executes at next-bar open). Paper only; no live
execution wiring.

Order lifecycle (all decisions use data through the current bar's
close — no lookahead):

1. Setup on bar i (``long_setup`` / ``short_setup`` from
   ``signals``) posts a limit order at ``vwap_day[i]``, effective
   from bar i+1. The order is valid for ``ORDER_VALID_BARS`` bars
   (bars i+1 .. i+6); if it never fills it is cancelled and counts
   as posted-not-filled.
2. Fill — TRADE-THROUGH only (``fill_mode="trade_through"``):
   a long order fills when a later bar's low is STRICTLY below
   the limit (``l < limit``); a short fills when a bar's high is
   STRICTLY above the limit (``h > limit``). A bar that merely
   touches the limit (``l == limit``) does NOT fill — a touch
   fill is the known Sharpe-inflating artefact (StratMill:
   touch-fill backtests print Sharpe ~2.14 where trade-through
   gives ~0.77; the same mechanism is why ``fill_mode="touch"``
   exists — as a falsification check, never as the headline).
   Fill price is the limit price (maker fill).
3. On fill, the exit orders are placed: target at entry +/-
   ``TARGET_ATR_MULT`` x ATR(14) (fill-bar ATR), stop at entry -/+
   ``STOP_ATR_MULT`` x ATR(14). Exits are also limit orders and
   fill on trade-through (long target: ``h > target``; long stop:
   ``l < stop``; mirrored for shorts), at the target/stop price.
   If a bar trades through BOTH the stop and the target, the stop
   is checked first (conservative — the adverse case wins ties).
   Exits are checked on bars AFTER the entry bar only.
4. Max hold: if the position is still open at bar entry+24 it
   exits at that bar's open (``max_hold``).
5. One position per coin at a time; one live order at a time; no
   new order is posted while a position is open or an order is
   live. Sizing is fixed ``NOTIONAL_USD`` per trade.

Costs are computed per trade under all three cost models
(``risk.COST_MODELS``) from the entry/exit notionals, so the same
trade list yields a net under each model:

    fees_model = rate_per_side_model x (entry_notional + exit_notional)
    net_model  = gross - fees_model

Metrics are reported per model: net, gross, fees, profit factor,
win rate, expectancy in $ and in bp/trade (net / entry notional
x 10,000 — with the fixed $10k notional, 1bp = $1 per trade),
Sharpe and max drawdown from the equity curve (haircut model).

Fill rate (posted vs filled) is tracked separately per mode —
a strategy that only works because its orders (almost) always
fill is not a maker strategy.
"""

import math

import numpy as np
import pandas as pd

from strategies.maker_pullback import risk as R

FILL_MODES = ("trade_through", "touch")


def _fees(rate_per_side: float, entry_notional: float, exit_notional: float) -> float:
    return rate_per_side * (entry_notional + exit_notional)


def run_engine(
    df: pd.DataFrame,
    fill_mode: str = "trade_through",
    notional: float = R.NOTIONAL_USD,
    warmup: int = R.WARMUP,
) -> dict:
    """Run the limit-order simulation over one coin's frame.

    ``df`` must carry ``long_setup`` / ``short_setup`` (signals),
    ``atr14`` and ``vwap_day`` (indicators). Returns a dict with
    the trades DataFrame, the equity curve, per-model metrics and
    the fill-rate counters.
    """
    if fill_mode not in FILL_MODES:
        raise ValueError(f"unknown fill_mode {fill_mode!r}; expected one of {FILL_MODES}")
    n = len(df)
    o = df["o"].to_numpy(dtype=float)
    h = df["h"].to_numpy(dtype=float)
    l = df["l"].to_numpy(dtype=float)
    c = df["c"].to_numpy(dtype=float)
    t = df["t"].to_numpy()
    atr = df["atr14"].to_numpy(dtype=float)
    vwap = df["vwap_day"].to_numpy(dtype=float)
    long_setup = df["long_setup"].fillna(False).to_numpy(bool)
    short_setup = df["short_setup"].fillna(False).to_numpy(bool)

    equity = float(notional)  # $10k start equity per coin
    eq_curve = np.full(n, np.nan)
    pos = None   # dict(side, entry, qty, target, stop, entry_bar, atr_v)
    order = None  # dict(side, limit, posted_bar)
    trades = []
    n_posted = 0
    n_filled = 0
    n_expired = 0

    def _close_position(i: int, exit_px: float, reason: str) -> None:
        nonlocal equity, pos
        qty = pos["qty"]
        entry = pos["entry"]
        side = pos["side"]
        gross = (exit_px - entry) * qty if side == "long" else (entry - exit_px) * qty
        entry_notional = entry * qty
        exit_notional = exit_px * qty
        row = {
            "entry_t": int(t[pos["entry_bar"]]),
            "exit_t": int(t[i]),
            "side": side,
            "entry_px": float(entry),
            "exit_px": float(exit_px),
            "qty": float(qty),
            "hold_bars": int(i - pos["entry_bar"]),
            "gross_pnl": float(gross),
            "entry_notional": float(entry_notional),
            "exit_notional": float(exit_notional),
            "exit_reason": reason,
        }
        for model, (fee, slip) in R.COST_MODELS.items():
            fees = _fees(fee + slip, entry_notional, exit_notional)
            row[f"fees_{model}_usd"] = float(fees)
            row[f"net_{model}_usd"] = float(gross - fees)
        trades.append(row)
        equity += row["net_haircut_usd"]
        pos = None

    for i in range(n):
        # 1) position exits (bars after the entry bar only)
        if pos is not None and i > pos["entry_bar"]:
            side = pos["side"]
            exit_px = None
            reason = None
            if side == "long":
                if l[i] < pos["stop"]:
                    exit_px = pos["stop"]
                    reason = "stop"
                elif h[i] > pos["target"]:
                    exit_px = pos["target"]
                    reason = "target"
            else:
                if h[i] > pos["stop"]:
                    exit_px = pos["stop"]
                    reason = "stop"
                elif l[i] < pos["target"]:
                    exit_px = pos["target"]
                    reason = "target"
            if exit_px is None and i - pos["entry_bar"] >= R.MAX_HOLD_BARS:
                exit_px = o[i]
                reason = "max_hold"
            if exit_px is not None:
                _close_position(i, float(exit_px), reason)

        # 2) live order: expiry, then fill check
        if pos is None and order is not None:
            if i - order["posted_bar"] > R.ORDER_VALID_BARS:
                n_expired += 1
                order = None
            else:
                filled = False
                if order["side"] == "long":
                    filled = l[i] < order["limit"] if fill_mode == "trade_through" else l[i] <= order["limit"]
                else:
                    filled = h[i] > order["limit"] if fill_mode == "trade_through" else h[i] >= order["limit"]
                if filled:
                    entry = float(order["limit"])
                    atr_v = float(atr[i])
                    if np.isfinite(atr_v) and atr_v > 0:
                        qty = notional / entry
                        if order["side"] == "long":
                            target = entry + R.TARGET_ATR_MULT * atr_v
                            stop = entry - R.STOP_ATR_MULT * atr_v
                        else:
                            target = entry - R.TARGET_ATR_MULT * atr_v
                            stop = entry + R.STOP_ATR_MULT * atr_v
                        pos = {
                            "side": order["side"],
                            "entry": entry,
                            "qty": qty,
                            "target": target,
                            "stop": stop,
                            "entry_bar": i,
                            "atr_v": atr_v,
                        }
                        n_filled += 1
                    order = None

        # 3) post a new order on a setup bar (flat, no live order)
        if pos is None and order is None and i >= warmup:
            if long_setup[i] and np.isfinite(vwap[i]):
                order = {"side": "long", "limit": float(vwap[i]), "posted_bar": i}
                n_posted += 1
            elif short_setup[i] and np.isfinite(vwap[i]):
                order = {"side": "short", "limit": float(vwap[i]), "posted_bar": i}
                n_posted += 1

        # 4) mark equity at close
        mtm = equity
        if pos is not None:
            q = pos["qty"]
            mtm = equity + ((c[i] - pos["entry"]) * q if pos["side"] == "long" else (pos["entry"] - c[i]) * q)
        eq_curve[i] = mtm

    eq_s = pd.Series(eq_curve, index=df.index).ffill().fillna(float(notional))
    trades_df = pd.DataFrame(trades)
    return {
        "trades": trades_df,
        "equity": eq_s,
        "n_posted": n_posted,
        "n_filled": n_filled,
        "n_expired": n_expired,
        "fill_rate": (n_filled / n_posted) if n_posted else 0.0,
        "metrics": {model: _metrics(trades_df, eq_s, model) for model in R.COST_MODELS},
    }


def _metrics(trades: pd.DataFrame, equity: pd.Series, model: str) -> dict:
    net_col = f"net_{model}_usd"
    fee_col = f"fees_{model}_usd"
    n = len(trades)
    if n == 0:
        return {
            "trades": 0,
            "win_rate": 0.0,
            "net_pnl_usd": 0.0,
            "gross_pnl_usd": 0.0,
            "total_fees_usd": 0.0,
            "sharpe": 0.0,
            "max_dd_pct": 0.0,
            "expectancy_usd": 0.0,
            "expectancy_bp": 0.0,
            "profit_factor": 0.0,
            "end_equity": float(equity.iloc[-1]) if len(equity) else 0.0,
        }
    net = trades[net_col]
    wins = net[net > 0]
    gross_win = float(wins.sum())
    gross_loss = float(-net[net <= 0].sum())
    # The equity curve is built on haircut-model nets (engine.py),
    # so Sharpe / max DD are meaningful only for that model; other
    # models report net/gross/fees/PF/WR/expectancy only.
    if model == "haircut":
        rets = equity.pct_change().fillna(0)
        sharpe = float(rets.mean() / rets.std() * math.sqrt(8760)) if rets.std() > 0 else 0.0
        dd = (equity - equity.cummax()) / equity.cummax()
        max_dd = float(dd.min() * 100)
        end_equity = float(equity.iloc[-1])
    else:
        sharpe = float("nan")
        max_dd = float("nan")
        end_equity = float("nan")
    expectancy_bp = float((net / trades["entry_notional"] * 10_000).mean())
    return {
        "trades": n,
        "win_rate": float(len(wins) / n),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades[fee_col].sum()),
        "sharpe": sharpe,
        "max_dd_pct": max_dd,
        "expectancy_usd": float(net.mean()),
        "expectancy_bp": expectancy_bp,
        "profit_factor": float(gross_win / gross_loss) if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0),
        "end_equity": end_equity,
    }
