"""Execution-layer A/B v2 (batch 59).

Re-runs three existing signal engines under three cost models on
the batch-59 extended window, using the shared harness. Each
strategy keeps its own indicators, signals, risk config and
WARMUP; only fee_rate/slippage_rate are overridden per cost
model (see cost_models.with_costs). No parameter tuning to PnL.
Identical logic to batch 57 (`strategies/execution_ab/ab.py`);
only the window and the data paths changed (repo-relative now,
so the runner works from any CWD).

Window: t in [1773525600000, 1796738400000) =
2026-03-14 22:00 UTC -> 2026-12-08 14:00 UTC, local candle
cache data/candles/{BTC,ETH,HYPE}_1h.csv (BTC/ETH 6,448 bars,
HYPE 6,446), $10k start per coin, funding OFF (same as every
batch 11-58 record).

Graduation rule (repo ledger, experiment #5): a strategy
graduates to forward paper ONLY if net > 0 under
maker_haircut (3bp/side adverse-selection haircut).
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dow_ind
from strategies.day_of_week_effect import risk as dow_risk
from strategies.day_of_week_effect import signals as dow_sig
from strategies.hammer import indicators as ham_ind
from strategies.hammer import risk as ham_risk
from strategies.hammer import signals as ham_sig
from strategies.pmo_price_momentum import indicators as pmo_ind
from strategies.pmo_price_momentum import risk as pmo_risk
from strategies.pmo_price_momentum import signals as pmo_sig

from .cost_models import COST_MODELS, SENSITIVITY_MODEL, CostModel, with_costs

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1796738400000  # 2026-12-08 14:00 UTC (exclusive)
COINS = ["BTC", "ETH", "HYPE"]
START_EQUITY = 10_000.0

#: Repo root, resolved from this file — never CWD-dependent.
REPO_ROOT = Path(__file__).resolve().parents[2]

#: slug -> (indicators module, signals module, risk module).
#: Each strategy's own WARMUP comes from its risk.py.
STRATEGIES = {
    "day_of_week_effect": (dow_ind, dow_sig, dow_risk),
    "hammer": (ham_ind, ham_sig, ham_risk),
    "pmo_price_momentum": (pmo_ind, pmo_sig, pmo_risk),
}

#: Batch-57 A/B nets on the window ending 2026-12-06 (different
#: window — for the window-difference note in BACKTEST.md, not
#: for comparison of equal windows).
PRIOR_HAIRCUT_NET = {
    "day_of_week_effect": 6667.42,
    "hammer": 3712.15,
    "pmo_price_momentum": 42.86,
}


def load_coin(coin: str, start_ms: int = START_MS, end_ms: int = END_MS) -> pd.DataFrame:
    """Load one coin's 1h candles from the local cache, windowed."""
    path = REPO_ROOT / "data" / "candles" / f"{coin}_1h.csv"
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= start_ms) & (df["t"] < end_ms)].reset_index(drop=True)
    return df


def _sharpe_maxdd(equity: pd.Series, bars_per_year: int = 8760):
    rets = equity.pct_change().fillna(0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(bars_per_year)) if rets.std() > 0 else 0.0
    dd = (equity - equity.cummax()) / equity.cummax()
    return sharpe, float(dd.min() * 100)


def combine_results(results: dict) -> dict:
    """Combine per-coin BacktestResults into one combined dict.

    Sums the three $10k equity curves (reindexed to the union of
    timestamps, forward-filled, leading gaps at $10k) and
    aggregates trades. gross = sum of trade gross_pnl; with
    funding off, net = gross - fees.
    """
    curves = []
    for coin in COINS:
        eq = results[coin].equity.copy()
        eq.index = load_coin(coin)["t"].to_numpy()
        curves.append(eq)
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(START_EQUITY)
    sharpe, maxdd = _sharpe_maxdd(summed)
    trades = pd.concat([results[c].trades for c in COINS], ignore_index=True)
    if "net_pnl" not in trades.columns:  # zero trades on every coin
        trades = pd.DataFrame(
            {"net_pnl": pd.Series(dtype=float),
             "gross_pnl": pd.Series(dtype=float),
             "fees_usd": pd.Series(dtype=float)}
        )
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
        "max_dd_pct": maxdd,
        "expectancy_usd": float(trades["net_pnl"].mean()) if n else 0.0,
        "profit_factor": pf,
        "end_equity": float(summed.iloc[-1]),
    }


def run_one(slug: str, model: CostModel) -> dict:
    """Run one strategy under one cost model; per-coin + combined."""
    ind, sig, risk_mod = STRATEGIES[slug]
    risk = with_costs(risk_mod.RISK, model)
    results = {}
    per_coin = {}
    for coin in COINS:
        df = load_coin(coin)
        df = sig.add_signals(ind.add_indicators(df))
        res = run_backtest(df, risk, coin=coin, interval="1h",
                           warmup=risk_mod.WARMUP, use_funding=False)
        results[coin] = res
        m = res.metrics()
        per_coin[coin] = {
            "bars": len(df),
            "trades": int(m["trades"]),
            "win_rate": m["win_rate"],
            "net_pnl_usd": m["net_pnl_usd"],
            "gross_pnl_usd": float(
                res.trades["gross_pnl"].sum()) if len(res.trades) else 0.0,
            "total_fees_usd": m["total_fees_usd"],
            "sharpe": m["sharpe"],
            "max_dd_pct": m["max_dd_pct"],
            "profit_factor": m["profit_factor"],
        }
    return {"per_coin": per_coin, "combined": combine_results(results)}


def graduation_verdict(haircut_net: float) -> str:
    """Graduation rule: net > 0 under maker_haircut (3bp/side)."""
    return "GRADUATE" if haircut_net > 0 else "NO-GO"


def run_ab(models=COST_MODELS, sensitivity=SENSITIVITY_MODEL) -> dict:
    """Run the full A/B: 3 strategies x 3 cost models + sensitivity.

    Returns {slug: {model_name: run_one(...)}} plus a
    ``sensitivity`` entry holding the haircut_2bp run per strategy.
    """
    out = {}
    for slug in STRATEGIES:
        out[slug] = {}
        for model in models:
            out[slug][model.name] = run_one(slug, model)
        out[slug]["sensitivity"] = run_one(slug, sensitivity)
    out["graduation"] = {
        slug: graduation_verdict(out[slug]["maker_haircut"]["combined"]["net_pnl_usd"])
        for slug in STRATEGIES
    }
    return out
