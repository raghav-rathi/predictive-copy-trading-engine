"""ALO fill-realism core for the dow+hammer pooled book (batch 64).

Question: the winners' primary cost model (maker-haircut 9bp RT)
assumes post-only entries fill. This unit replays every baseline
closed trade as a post-only (ALO) limit order at the signal-bar
close and checks, on 1h OHLC, whether price ever traded strictly
through that limit within K=4 bars.

Mechanics (pre-registered in CALIBRATION.md):
  * signal bar = bar before the baseline entry bar (baseline entry
    executes at entry-bar open on the prior bar's signal);
    limit = signal-bar close.
  * limit rests for K bars starting with the entry bar.
  * fill iff some bar in the window trades STRICTLY through the
    limit (long: low < limit; short: high > limit). A touch
    (low == limit) does not fill — queue position is not modelled,
    so strict-through is the honest proxy.
  * filled trades keep baseline exit/quantity/fees; gross PnL is
    adjusted for the entry-price difference (limit vs baseline
    entry): long += (entry_px - limit) * qty,
    short += (limit - entry_px) * qty. Net = adjusted gross - fees.
  * unfilled trades are missed: no position, no PnL.

Filled/missed partition the same baseline trade set — diagnostic
only, never double-count. Sizing/compounding is inherited from the
baseline run; a miss does not free the slot for later signals here.

Gate (haircut model): PASS only if fill rate >= 60% AND filled-book
expectancy >= 70% of baseline expectancy.

Paper only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = ["profit_factor", "trade_metrics", "simulate_fills",
           "summarize", "evaluate_gate"]

K_BARS = 4
FILL_RATE_MIN = 0.60
EXPECTANCY_RATIO_MIN = 0.70


def profit_factor(pnls) -> float:
    x = np.asarray(pnls, dtype=float)
    gross_win = float(x[x > 0].sum())
    gross_loss = float(-x[x <= 0].sum())
    if gross_loss > 0:
        return gross_win / gross_loss
    return float("inf") if gross_win > 0 else 0.0


def trade_metrics(net, gross, fees) -> dict:
    """Trade-level metrics from parallel PnL arrays. Empty-safe."""
    net = np.asarray(net, dtype=float)
    n = len(net)
    if n == 0:
        return {"trades": 0, "win_rate": 0.0, "net_pnl_usd": 0.0,
                "gross_pnl_usd": 0.0, "total_fees_usd": 0.0,
                "expectancy_usd": 0.0, "profit_factor": 0.0,
                "net_positive": False}
    return {
        "trades": int(n),
        "win_rate": float((net > 0).mean()),
        "net_pnl_usd": float(net.sum()),
        "gross_pnl_usd": float(np.asarray(gross, dtype=float).sum()),
        "total_fees_usd": float(np.asarray(fees, dtype=float).sum()),
        "expectancy_usd": float(net.mean()),
        "profit_factor": profit_factor(net),
        "net_positive": bool(net.sum() > 0),
    }


def _frame_metrics(frame: pd.DataFrame, net_col: str,
                   gross_col: str) -> dict:
    if len(frame) == 0:
        return trade_metrics([], [], [])
    return trade_metrics(frame[net_col].to_numpy(float),
                         frame[gross_col].to_numpy(float),
                         frame["fees_usd"].to_numpy(float))


def simulate_fills(trades: pd.DataFrame, candles: dict,
                   k_bars: int = K_BARS) -> pd.DataFrame:
    """Annotate baseline trades with ALO fill outcome.

    trades: columns coin, side, entry_t, exit_t, entry_px, exit_px,
    qty, gross_pnl, fees_usd, net_pnl (underlying optional).
    candles: {coin: DataFrame with t, h, l, c sorted by t}.
    Adds: limit_px, filled, fill_delay_bars (0 = entry bar, -1 =
    unfilled), fill_after_exit, adj_gross_pnl, adj_net_pnl
    (adjusted values equal baseline for unfilled rows; they are
    only *realised* for filled rows — see summarize).
    """
    required = ("coin", "side", "entry_t", "exit_t", "entry_px",
                "qty", "gross_pnl", "fees_usd", "net_pnl")
    for col in required:
        if col not in trades.columns:
            raise ValueError(f"trades missing column {col!r}")
    out = trades.copy().reset_index(drop=True)
    index_of = {}
    arrays = {}
    for coin, df in candles.items():
        df = df.sort_values("t").reset_index(drop=True)
        index_of[coin] = {int(t): i for i, t in enumerate(df["t"])}
        arrays[coin] = (df["h"].to_numpy(float), df["l"].to_numpy(float),
                        df["c"].to_numpy(float))

    limit_px = np.full(len(out), np.nan)
    filled = np.zeros(len(out), dtype=bool)
    delay = np.full(len(out), -1, dtype=int)
    after_exit = np.zeros(len(out), dtype=bool)
    adj_gross = out["gross_pnl"].to_numpy(float).copy()

    for row in range(len(out)):
        coin = out.at[row, "coin"]
        if coin not in arrays:
            raise ValueError(f"no candles for coin {coin!r}")
        entry_idx = index_of[coin].get(int(out.at[row, "entry_t"]))
        if entry_idx is None or entry_idx == 0:
            raise ValueError(
                f"entry_t {out.at[row, 'entry_t']} not in {coin} candles "
                "or has no signal bar before it")
        highs, lows, closes = arrays[coin]
        limit = float(closes[entry_idx - 1])  # signal-bar close
        limit_px[row] = limit
        side = out.at[row, "side"]
        exit_idx = index_of[coin].get(int(out.at[row, "exit_t"]))
        for d in range(k_bars):
            j = entry_idx + d
            if j >= len(closes):
                break
            through = lows[j] < limit if side == "long" else highs[j] > limit
            if through:
                filled[row] = True
                delay[row] = d
                after_exit[row] = bool(exit_idx is not None and j > exit_idx)
                entry_px = float(out.at[row, "entry_px"])
                qty = float(out.at[row, "qty"])
                improvement = ((entry_px - limit) if side == "long"
                               else (limit - entry_px)) * qty
                adj_gross[row] += improvement
                break

    out["limit_px"] = limit_px
    out["filled"] = filled
    out["fill_delay_bars"] = delay
    out["fill_after_exit"] = after_exit
    out["adj_gross_pnl"] = adj_gross
    out["adj_net_pnl"] = adj_gross - out["fees_usd"].to_numpy(float)
    return out


def summarize(annotated: pd.DataFrame) -> dict:
    """Baseline vs filled vs missed books + selection gap.

    Filled book realises adj_* PnL; missed book is reported at its
    baseline PnL (what was given up) — the two are a partition of
    the baseline trades, never additive books.
    """
    filled = annotated[annotated["filled"]]
    missed = annotated[~annotated["filled"]]
    baseline = _frame_metrics(annotated, "net_pnl", "gross_pnl")
    filled_m = _frame_metrics(filled, "adj_net_pnl", "adj_gross_pnl")
    filled_at_baseline = _frame_metrics(filled, "net_pnl", "gross_pnl")
    missed_m = _frame_metrics(missed, "net_pnl", "gross_pnl")
    n = len(annotated)
    delay_counts = {int(d): int((filled["fill_delay_bars"] == d).sum())
                    for d in sorted(filled["fill_delay_bars"].unique())} \
        if len(filled) else {}
    return {
        "baseline": baseline,
        "filled_book": filled_m,
        "filled_at_baseline_prices": filled_at_baseline,
        "missed_at_baseline_prices": missed_m,
        "fill_rate": float(len(filled) / n) if n else 0.0,
        "filled_trades": int(len(filled)),
        "missed_trades": int(len(missed)),
        "fill_delay_bars_counts": delay_counts,
        "fills_after_baseline_exit": int(annotated["fill_after_exit"].sum()),
        "entry_price_improvement_usd": float(
            filled_m["net_pnl_usd"] - filled_at_baseline["net_pnl_usd"]),
        "selection_gap_expectancy_usd": float(
            filled_at_baseline["expectancy_usd"]
            - missed_m["expectancy_usd"]) if len(missed) else 0.0,
        "expectancy_ratio_filled_vs_baseline": float(
            filled_m["expectancy_usd"] / baseline["expectancy_usd"])
        if baseline["expectancy_usd"] != 0 else 0.0,
        "partition_check": {
            "filled_plus_missed_trades": int(len(filled) + len(missed)),
            "baseline_trades": int(n),
            "partitions_exactly": bool(len(filled) + len(missed) == n),
        },
    }


def evaluate_gate(summary: dict) -> dict:
    """Pre-registered gate (CALIBRATION.md): both conditions required.

    PASS only if fill rate >= 60% AND filled-book expectancy
    >= 70% of baseline expectancy. Fails closed on empty input or
    non-positive baseline expectancy (ratio meaningless there).
    """
    baseline_exp = summary["baseline"]["expectancy_usd"]
    cond_fill = bool(summary["baseline"]["trades"] > 0
                     and summary["fill_rate"] >= FILL_RATE_MIN)
    cond_exp = bool(baseline_exp > 0
                    and summary["expectancy_ratio_filled_vs_baseline"]
                    >= EXPECTANCY_RATIO_MIN)
    return {
        "fill_rate": summary["fill_rate"],
        "fill_rate_min": FILL_RATE_MIN,
        "fill_rate_ok": cond_fill,
        "expectancy_ratio_filled_vs_baseline":
            summary["expectancy_ratio_filled_vs_baseline"],
        "expectancy_ratio_min": EXPECTANCY_RATIO_MIN,
        "expectancy_ok": cond_exp,
        "passes": bool(cond_fill and cond_exp),
    }
