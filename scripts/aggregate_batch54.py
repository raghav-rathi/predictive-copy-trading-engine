#!/usr/bin/env python3
"""Aggregate batch-54 backtests into one combined print.

Re-runs every batch-54 strategy's backtest in-process on the fixed
window and aggregates the trade frames directly (trades, wins, win
rate, net PnL, gross win/loss, profit factor, expectancy, total fees)
plus the summed multi-strategy equity curve (Sharpe, MaxDD) — so the
batch-combined figures are computed independently of any single
strategy's run_backtest.py printout.

Paper only. Run from the repo root:
    python3 scripts/aggregate_batch54.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd

from strategies.backtest import run_backtest
import importlib

START_MS = 1773525600000
END_MS = 1796306400000
SLUGS = [
    "keltner_channel", "obv_system", "triple_ema", "kst_oscillator",
    "detrended_oscillator", "price_channel", "ma_ribbon", "vwap_bands",
    "williams_fractal", "hurst_exponent", "kalman_filter_trend",
    "relative_vigor",
]
COINS = ["BTC", "ETH", "HYPE"]
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "candles")


def load_coin(coin: str) -> pd.DataFrame:
    df = pd.read_csv(os.path.join(DATA_DIR, f"{coin}_1h.csv"))
    df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)]
    return df.drop_duplicates(subset="t", keep="first").sort_values("t").reset_index(drop=True)


def main() -> int:
    all_trades = []
    curves = []
    total_fees = 0.0
    for slug in SLUGS:
        mod = importlib.import_module(f"strategies.{slug}")
        for coin in COINS:
            df = mod.signals.add_signals(mod.indicators.add_indicators(load_coin(coin)))
            res = run_backtest(df, mod.risk.RISK, coin=coin, interval="1h",
                               warmup=mod.risk.WARMUP, use_funding=False)
            total_fees += res.metrics()["total_fees_usd"]
            tr = res.trades.copy()
            tr["strategy"] = slug
            tr["coin"] = coin
            all_trades.append(tr)
            curves.append(pd.Series(res.equity.to_numpy(), index=df["t"].to_numpy()))
    tr = pd.concat(all_trades, ignore_index=True)
    n = len(tr)
    wins = int((tr["net_pnl"] > 0).sum())
    gw = float(tr[tr["net_pnl"] > 0]["net_pnl"].sum())
    gl = float(-tr[tr["net_pnl"] <= 0]["net_pnl"].sum())
    net = float(tr["net_pnl"].sum())
    print(f"trades={n} wins={wins} win_rate={100 * wins / n:.2f}% "
          f"net={net:.2f} gross_before_fees={net + total_fees:.2f} "
          f"fees={total_fees:.2f} PF={gw / gl:.4f} expectancy={net / n:.2f}")
    union_idx = sorted(set().union(*[set(s.index) for s in curves]))
    summed = pd.Series(0.0, index=union_idx, dtype=float)
    for s in curves:
        summed = summed + s.reindex(union_idx).ffill().fillna(10000.0)
    rets = summed.pct_change().fillna(0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(8760)) if rets.std() > 0 else 0.0
    roll_max = summed.cummax()
    max_dd = float(((summed - roll_max) / roll_max).min() * 100)
    print(f"curve start=${summed.iloc[0]:.2f} end=${summed.iloc[-1]:.2f} "
          f"equity_net={summed.iloc[-1] - summed.iloc[0]:.2f} "
          f"sharpe={sharpe:.2f} maxdd={max_dd:.2f}%")
    print(f"gap closed-sum vs curve: {net - (summed.iloc[-1] - summed.iloc[0]):.2f}")
    print("per-coin net:")
    print(tr.groupby("coin")["net_pnl"].agg(["sum", "count"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
