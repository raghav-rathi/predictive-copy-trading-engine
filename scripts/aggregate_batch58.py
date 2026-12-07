#!/usr/bin/env python3
"""Aggregate batch-58 directional trade frames + fade_v2 book totals.

Runs piercing_line and weekend_effect backtests in-process on the
fixed batch-58 window (taker model) and combines their trade frames
exactly; fade_v2's per-trade aggregates come from its results.json
(its book is maker-fee by design — disclosed, not re-based).
forward_paper's 7 paper trades are EXCLUDED: they replay the
already-shipped day_of_week_effect / hammer signals, so counting
them would double-count. slow_copy_v2 made 0 trades; markout_universe
is a scorer with no book.

Paper only. Run from the repo root:
    python3 scripts/aggregate_batch58.py
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.piercing_line import indicators as pl_ind
from strategies.piercing_line import risk as pl_risk
from strategies.piercing_line import signals as pl_sig
from strategies.weekend_effect import indicators as we_ind
from strategies.weekend_effect import risk as we_risk
from strategies.weekend_effect import signals as we_sig

START_MS = 1773525600000
END_MS = 1796652000000
COINS = ["BTC", "ETH", "HYPE"]


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join("data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)].reset_index(drop=True)
    return df


def directional_frames():
    """(trades DataFrame, per-unit dict) for the two directional units, taker model."""
    frames = []
    per_unit = {}
    for slug, ind, sig, risk in (
        ("piercing_line", pl_ind, pl_sig, pl_risk),
        ("weekend_effect", we_ind, we_sig, we_risk),
    ):
        unit_trades = []
        for coin in COINS:
            df = load_coin(coin)
            df = sig.add_signals(ind.add_indicators(df))
            res = run_backtest(df, risk.RISK, coin=coin, interval="1h",
                               warmup=risk.WARMUP, use_funding=False)
            t = res.trades.copy()
            t["strategy"] = slug
            t["coin"] = coin
            unit_trades.append(t)
        u = pd.concat(unit_trades, ignore_index=True) if unit_trades else pd.DataFrame()
        frames.append(u)
        wins = u[u["net_pnl"] > 0] if len(u) else u
        per_unit[slug] = {
            "trades": int(len(u)),
            "wins": int(len(wins)),
            "net": float(u["net_pnl"].sum()) if len(u) else 0.0,
            "gross_win": float(wins["net_pnl"].sum()) if len(wins) else 0.0,
            "gross_loss": float(-u[u["net_pnl"] <= 0]["net_pnl"].sum()) if len(u) else 0.0,
            "fees": float(u["fees_usd"].sum()) if len(u) else 0.0,
        }
    all_trades = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return all_trades, per_unit


def main() -> int:
    trades, per_unit = directional_frames()
    fade = json.load(open("strategies/fade_v2/results.json"))["book"]
    # Fade aggregates: wins/losses counts are exact in results.json;
    # win/loss dollar sums are derived from its net + PF (exact to
    # rounding), because the per-trade frame is not persisted.
    fade_net = float(fade["net"])
    fade_pf = float(fade["profit_factor"])
    fade_loss = fade_net / (fade_pf - 1.0) if fade_pf > 1 else 0.0
    fade_win = fade_loss + fade_net
    d_win = float(trades[trades["net_pnl"] > 0]["net_pnl"].sum())
    d_loss = float(-trades[trades["net_pnl"] <= 0]["net_pnl"].sum())
    total_trades = int(len(trades)) + int(fade["n_trades"])
    total_wins = int((trades["net_pnl"] > 0).sum()) + int(fade["wins"])
    net = float(trades["net_pnl"].sum()) + fade_net
    gross = float(trades["net_pnl"].sum() + trades["fees_usd"].sum()) + float(fade["gross"])
    fees = float(trades["fees_usd"].sum()) + float(fade["fees"])
    pf = (d_win + fade_win) / (d_loss + fade_loss) if (d_loss + fade_loss) > 0 else 0.0
    out = {
        "directional": per_unit,
        "fade_v2": {
            "trades": int(fade["n_trades"]), "wins": int(fade["wins"]),
            "net": fade_net, "gross": float(fade["gross"]),
            "fees": float(fade["fees"]), "pf": fade_pf,
        },
        "combined": {
            "trades": total_trades,
            "wins": total_wins,
            "win_rate": total_wins / total_trades if total_trades else 0.0,
            "net_usd": net,
            "gross_usd": gross,
            "fees_usd": fees,
            "profit_factor": pf,
            "expectancy_usd": net / total_trades if total_trades else 0.0,
        },
        "excluded_forward_paper_trades": 7,
        "note": ("Directional legs are taker-model (11bp round trip); "
                 "fade_v2 is maker-fee by design. forward_paper's 7 paper "
                 "trades excluded (replay of shipped dow/hammer)."),
    }
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
