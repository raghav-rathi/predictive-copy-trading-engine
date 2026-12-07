"""Backtest runner for piercing_line on the local candle cache.

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv, drops duplicate
timestamps (keep first), filters to the fixed batch-58 window
t in [1773525600000, 1796652000000) (2026-03-14 22:00 UTC ->
2026-12-07 14:00 UTC exclusive, last bar 2026-12-07 13:00 UTC),
then runs strategies.backtest.run_backtest per coin with
use_funding=False and $10k start equity.

Two cost models, same signals/sizing/stops in both:
  taker         -- fee 0.045%/side + slip 0.01%/side (11bp round trip)
  maker_haircut -- fee 0.015%/side + slip 0.03%/side adverse-selection
                   haircut (9bp round trip; see
                   strategies/execution_ab/cost_models.py)

Usage (from repo root):
    python3 strategies/piercing_line/run_backtest.py
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.backtest import run_backtest
from strategies.execution_ab.cost_models import MAKER_HAIRCUT, TAKER, with_costs
from strategies.piercing_line import indicators, risk, signals

START_MS = 1773525600000
END_MS = 1796652000000
COINS = ["BTC", "ETH", "HYPE"]
MODELS = (("taker", TAKER), ("maker_haircut", MAKER_HAIRCUT))


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join("data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)].reset_index(drop=True)
    return df


def _sharpe_maxdd(equity: pd.Series, bars_per_year: int = 8760):
    rets = equity.pct_change().fillna(0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(bars_per_year)) if rets.std() > 0 else 0.0
    dd = (equity - equity.cummax()) / equity.cummax()
    return sharpe, float(dd.min() * 100)


def _trade_bp(trades: pd.DataFrame):
    """Per-trade expectancy in bp: net and gross PnL vs entry notional."""
    if len(trades) == 0:
        return 0.0, 0.0
    notional = trades["entry_px"] * trades["qty"]
    net_bp = (trades["net_pnl"] / notional * 10_000).mean()
    gross_bp = (trades["gross_pnl"] / notional * 10_000).mean()
    return float(net_bp), float(gross_bp)


def _combined(results: dict[str, object], coins: list[str]) -> dict:
    """Combine per-coin results into one $30k equity curve + trade pool."""
    curves = []
    for coin in coins:
        eq = results[coin].equity.copy()
        eq.index = load_coin(coin)["t"].to_numpy()
        curves.append(eq)
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(10_000.0)
    sharpe, maxdd = _sharpe_maxdd(summed)
    trades = pd.concat([results[c].trades for c in coins], ignore_index=True)
    if "net_pnl" not in trades.columns:  # zero trades on every coin
        trades = pd.DataFrame(
            {
                "net_pnl": pd.Series(dtype=float),
                "gross_pnl": pd.Series(dtype=float),
                "fees_usd": pd.Series(dtype=float),
                "entry_px": pd.Series(dtype=float),
                "qty": pd.Series(dtype=float),
            }
        )
    wins = trades[trades["net_pnl"] > 0]
    gross_win = wins["net_pnl"].sum()
    gross_loss = -trades[trades["net_pnl"] <= 0]["net_pnl"].sum()
    total_trades = len(trades)
    win_rate = len(wins) / total_trades if total_trades else 0.0
    pf = gross_win / gross_loss if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0)
    net_bp, gross_bp = _trade_bp(trades)
    return {
        "trades": total_trades,
        "win_rate": win_rate,
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "net_pnl_usd": float(trades["net_pnl"].sum()),
        "sharpe": sharpe,
        "max_dd_pct": maxdd,
        "expectancy_usd": float(trades["net_pnl"].mean()) if total_trades else 0.0,
        "expectancy_net_bp": net_bp,
        "expectancy_gross_bp": gross_bp,
        "profit_factor": pf,
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "end_equity": float(summed.iloc[-1]),
    }


def main() -> None:
    out = {}
    for model_name, model in MODELS:
        model_risk = with_costs(risk.RISK, model)
        results = {}
        print(f"--- {model_name}: {model.description} "
              f"({model.round_trip_bp:.0f}bp round trip) ---")
        for coin in COINS:
            df = load_coin(coin)
            df = signals.add_signals(indicators.add_indicators(df))
            res = run_backtest(df, model_risk, coin=coin, interval="1h",
                               warmup=risk.WARMUP, use_funding=False)
            results[coin] = res
            m = res.metrics()
            net_bp, gross_bp = _trade_bp(res.trades)
            gross = float(res.trades["gross_pnl"].sum()) if len(res.trades) else 0.0
            exits = res.trades["exit_reason"].value_counts().to_dict() if len(res.trades) else {}
            print(f"{coin}: bars={len(df)} trades={m['trades']} "
                  f"win%={100 * m['win_rate']:.1f} gross=${gross:.2f} "
                  f"net=${m['net_pnl_usd']:.2f} sharpe={m['sharpe']:.2f} "
                  f"maxDD={m['max_dd_pct']:.1f}% "
                  f"expectancy=${m['expectancy_usd']:.2f} "
                  f"(net {net_bp:.1f}bp/trade, gross {gross_bp:.1f}bp/trade) "
                  f"PF={m['profit_factor']:.2f} fees=${m['total_fees_usd']:.2f} "
                  f"exits={exits}")
            out.setdefault(coin, {})[model_name] = {
                "bars": len(df),
                "trades": int(m["trades"]),
                "win_rate": m["win_rate"],
                "gross_pnl_usd": gross,
                "net_pnl_usd": m["net_pnl_usd"],
                "sharpe": m["sharpe"],
                "max_dd_pct": m["max_dd_pct"],
                "expectancy_usd": m["expectancy_usd"],
                "expectancy_net_bp": net_bp,
                "expectancy_gross_bp": gross_bp,
                "profit_factor": m["profit_factor"],
                "total_fees_usd": m["total_fees_usd"],
                "exits": {str(k): int(v) for k, v in exits.items()},
            }
        comb = _combined(results, COINS)
        print(f"COMBINED: trades={comb['trades']} win%={100 * comb['win_rate']:.1f} "
              f"gross=${comb['gross_pnl_usd']:.2f} net=${comb['net_pnl_usd']:.2f} "
              f"sharpe={comb['sharpe']:.2f} maxDD={comb['max_dd_pct']:.1f}% "
              f"expectancy=${comb['expectancy_usd']:.2f} "
              f"(net {comb['expectancy_net_bp']:.1f}bp/trade, "
              f"gross {comb['expectancy_gross_bp']:.1f}bp/trade) "
              f"PF={comb['profit_factor']:.2f} fees=${comb['total_fees_usd']:.2f} "
              f"start=$30000.00 end=${comb['end_equity']:.2f}")
        out.setdefault("combined", {})[model_name] = comb

    print("JSON:" + json.dumps(out))


if __name__ == "__main__":
    main()
