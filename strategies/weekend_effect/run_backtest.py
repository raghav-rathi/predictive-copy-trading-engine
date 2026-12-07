"""Backtest runner for weekend_effect on the local candle cache.

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv, drops duplicate
timestamps (keep first), filters to the fixed batch-58 window
t in [1773525600000, 1796652000000) (2026-03-14 22:00 UTC ->
2026-12-07 14:00 UTC exclusive, last bar 2026-12-07 13:00 UTC),
then runs strategies.backtest.run_backtest per coin with
use_funding=False and $10k start equity.

Two cost models, identical signals/sizing/risk, only the
fee/slippage pair changes (strategies/execution_ab/cost_models):

    taker          fee 0.045%/side + 0.01% slippage/side = 11bp round trip
    maker_haircut  fee 0.015%/side + 0.03% slippage/side =  9bp round trip
                   (maker fee + adverse-selection haircut; graduation model)

Expectancy in bp/trade is net (or gross) expectancy in USD divided
by the mean trade notional, x10000. Gross PnL and net PnL are both
reported; net = gross - fees (funding off).

Usage (from repo root):
    python3 strategies/weekend_effect/run_backtest.py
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
from strategies.weekend_effect import indicators, risk, signals

START_MS = 1773525600000
END_MS = 1796652000000
COINS = ["BTC", "ETH", "HYPE"]
MODELS = (TAKER, MAKER_HAIRCUT)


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


def _weekend_counts(sig: pd.DataFrame) -> dict:
    """Fridays available, traded-signal weekends, filter skips."""
    fri19 = (sig["weekday"].to_numpy(int) == 4) & (sig["hour"].to_numpy(int) == 19)
    fri_ret = sig["fri_ret"].to_numpy(float)
    has_dir = fri19 & ~pd.isna(fri_ret) & (fri_ret != 0)
    skipped = has_dir & (
        (sig["h"] - sig["l"]).to_numpy(float)
        > signals.RANGE_ATR_MULT * sig["atr14"].to_numpy(float)
    )
    return {
        "weekends_available": int(fri19.sum()),
        "weekends_with_direction": int(has_dir.sum()),
        "weekends_skipped_by_filter": int(skipped.sum()),
    }


def _summarize(trades: pd.DataFrame) -> dict:
    """Per-trade stats from a trades frame (may be empty)."""
    n = len(trades)
    if n == 0:
        return {
            "trades": 0,
            "win_rate": 0.0,
            "net_pnl_usd": 0.0,
            "gross_pnl_usd": 0.0,
            "total_fees_usd": 0.0,
            "profit_factor": 0.0,
            "expectancy_usd": 0.0,
            "expectancy_bp": 0.0,
            "gross_expectancy_bp": 0.0,
        }
    wins = trades[trades["net_pnl"] > 0]
    gross_win = wins["net_pnl"].sum()
    gross_loss = -trades[trades["net_pnl"] <= 0]["net_pnl"].sum()
    pf = gross_win / gross_loss if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0)
    notionals = (trades["entry_px"] * trades["qty"]).to_numpy(float)
    avg_notional = float(np.mean(notionals)) if len(notionals) else 0.0
    exp_usd = float(trades["net_pnl"].mean())
    gross_exp_usd = float(trades["gross_pnl"].mean())
    return {
        "trades": int(n),
        "win_rate": float(len(wins) / n),
        "net_pnl_usd": float(trades["net_pnl"].sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "profit_factor": float(pf),
        "expectancy_usd": exp_usd,
        "expectancy_bp": exp_usd / avg_notional * 10_000.0 if avg_notional else 0.0,
        "gross_expectancy_bp": gross_exp_usd / avg_notional * 10_000.0 if avg_notional else 0.0,
    }


def _line(tag: str, s: dict, sharpe: float, maxdd: float) -> str:
    return (
        f"{tag}: trades={s['trades']} win%={100 * s['win_rate']:.1f} "
        f"net=${s['net_pnl_usd']:.2f} gross=${s['gross_pnl_usd']:.2f} "
        f"fees=${s['total_fees_usd']:.2f} PF={s['profit_factor']:.2f} "
        f"sharpe={sharpe:.2f} maxDD={maxdd:.1f}% "
        f"exp=${s['expectancy_usd']:.2f} ({s['expectancy_bp']:.1f}bp/trade) "
        f"gross_exp={s['gross_expectancy_bp']:.1f}bp/trade"
    )


def main() -> None:
    frames = {}
    counts = {}
    for coin in COINS:
        df = load_coin(coin)
        sig = signals.add_signals(indicators.add_indicators(df))
        frames[coin] = sig
        counts[coin] = _weekend_counts(sig)
        print(
            f"{coin}: bars={len(df)} weekends_available={counts[coin]['weekends_available']} "
            f"with_direction={counts[coin]['weekends_with_direction']} "
            f"skipped_by_filter={counts[coin]['weekends_skipped_by_filter']}"
        )

    out = {}
    for model in MODELS:
        model_risk = with_costs(risk.RISK, model)
        print(f"--- cost model: {model.name} ({model.round_trip_bp:.0f}bp round trip) ---")
        results = {}
        for coin in COINS:
            res = run_backtest(frames[coin], model_risk, coin=coin, interval="1h",
                               warmup=risk.WARMUP, use_funding=False)
            results[coin] = res
            m = res.metrics()
            s = _summarize(res.trades)
            exits = res.trades["exit_reason"].value_counts().to_dict() if len(res.trades) else {}
            print(_line(coin, s, m["sharpe"], m["max_dd_pct"]) + f" exits={exits}")
            out.setdefault(coin, {})[model.name] = {
                "bars": len(frames[coin]),
                "trades": s["trades"],
                "win_rate": s["win_rate"],
                "net_pnl_usd": s["net_pnl_usd"],
                "gross_pnl_usd": s["gross_pnl_usd"],
                "total_fees_usd": s["total_fees_usd"],
                "profit_factor": s["profit_factor"],
                "sharpe": m["sharpe"],
                "max_dd_pct": m["max_dd_pct"],
                "expectancy_usd": s["expectancy_usd"],
                "expectancy_bp": s["expectancy_bp"],
                "gross_expectancy_bp": s["gross_expectancy_bp"],
                "exits": {str(k): int(v) for k, v in exits.items()},
                **counts[coin],
            }

        # Combined: sum the three $10k equity curves (reindex to the union
        # of timestamps, forward-fill, leading gaps at $10k) -> $30k curve.
        curves = []
        for coin in COINS:
            eq = results[coin].equity.copy()
            eq.index = load_coin(coin)["t"].to_numpy()
            curves.append(eq)
        union = sorted(set().union(*[set(c.index) for c in curves]))
        summed = pd.Series(0.0, index=union)
        for c in curves:
            summed = summed + c.reindex(union).ffill().fillna(10_000.0)
        sharpe, maxdd = _sharpe_maxdd(summed)
        trades = pd.concat([results[c].trades for c in COINS], ignore_index=True)
        if "net_pnl" not in trades.columns:  # zero trades on every coin
            trades = pd.DataFrame({"net_pnl": pd.Series(dtype=float),
                                   "gross_pnl": pd.Series(dtype=float),
                                   "fees_usd": pd.Series(dtype=float),
                                   "entry_px": pd.Series(dtype=float),
                                   "qty": pd.Series(dtype=float)})
        s = _summarize(trades)
        print(_line("COMBINED", s, sharpe, maxdd)
              + f" start=${summed.iloc[0]:.2f} end=${summed.iloc[-1]:.2f}")
        out.setdefault("combined", {})[model.name] = {
            "trades": s["trades"],
            "win_rate": s["win_rate"],
            "net_pnl_usd": s["net_pnl_usd"],
            "gross_pnl_usd": s["gross_pnl_usd"],
            "total_fees_usd": s["total_fees_usd"],
            "profit_factor": s["profit_factor"],
            "sharpe": sharpe,
            "max_dd_pct": maxdd,
            "expectancy_usd": s["expectancy_usd"],
            "expectancy_bp": s["expectancy_bp"],
            "gross_expectancy_bp": s["gross_expectancy_bp"],
            "end_equity": float(summed.iloc[-1]),
            "weekends_available": sum(counts[c]["weekends_available"] for c in COINS),
            "weekends_skipped_by_filter": sum(counts[c]["weekends_skipped_by_filter"] for c in COINS),
        }

    print("JSON:" + json.dumps(out))


if __name__ == "__main__":
    main()
