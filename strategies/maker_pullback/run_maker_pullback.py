"""Backtest runner for maker_pullback.

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative
paths), drops duplicate timestamps, filters to the fixed batch-60
window t in [1773525600000, 1796824800000) (2026-03-14 22:00 UTC ->
2026-12-09 14:00 UTC exclusive, last bar 2026-12-09 13:00 UTC),
then runs engine.run_engine per coin with $10k notional per trade
and $10k start equity per coin.

Two fill modes are run for the falsification check:
  trade_through -- the headline mode: a limit fills ONLY when a
                   bar's low/high trades STRICTLY through it.
  touch         -- a bar that merely touches the limit fills.
                   If the strategy only works here, it FAILS
                   (touch-fill backtests inflate Sharpe ~2.14 ->
                   ~0.77 — StratMill).

Each mode reports per-coin and combined metrics under all three
cost models (haircut 9bp RT primary; taker 11bp and naive 3bp as
sensitivities), plus posted/filled counts (fill rate).

Gate (fixed before running, see CALIBRATION.md): under the haircut
model PF > 1.2 AND >= 50 trades AND expectancy > 15bp/trade at
taker costs. The touch-fill comparison is a falsification check:
if trade-through FAILS the gate while touch PASSES it, the verdict
is FAIL (the edge was a fill artefact).

Usage (from repo root):
    python3 strategies/maker_pullback/run_maker_pullback.py
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.maker_pullback import engine, indicators, risk, signals

START_MS = 1773525600000
END_MS = 1796824800000
COINS = ["BTC", "ETH", "HYPE"]
FILL_MODES = ("trade_through", "touch")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)].reset_index(drop=True)
    return df


def _combined_metrics(runs: dict) -> dict:
    """Combine per-coin engine runs into one $30k-curve summary."""
    curves = []
    trades_list = []
    for coin in COINS:
        eq = runs[coin]["equity"].copy()
        eq.index = load_coin(coin)["t"].to_numpy()
        curves.append(eq)
        trades_list.append(runs[coin]["trades"])
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(10_000.0)
    rets = summed.pct_change().fillna(0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(8760)) if rets.std() > 0 else 0.0
    dd = (summed - summed.cummax()) / summed.cummax()
    trades = pd.concat(trades_list, ignore_index=True)
    out = {
        "trades": int(len(trades)),
        "sharpe_haircut": sharpe,
        "max_dd_pct_haircut": float(dd.min() * 100),
        "end_equity": float(summed.iloc[-1]),
        "n_posted": int(sum(runs[c]["n_posted"] for c in COINS)),
        "n_filled": int(sum(runs[c]["n_filled"] for c in COINS)),
        "n_expired": int(sum(runs[c]["n_expired"] for c in COINS)),
        "fill_rate": float(sum(runs[c]["n_filled"] for c in COINS) / sum(runs[c]["n_posted"] for c in COINS)) if sum(runs[c]["n_posted"] for c in COINS) else 0.0,
    }
    for model in risk.COST_MODELS:
        net_col = f"net_{model}_usd"
        fee_col = f"fees_{model}_usd"
        if len(trades) == 0 or net_col not in trades.columns:
            out[model] = {
                "trades": 0, "win_rate": 0.0, "net_pnl_usd": 0.0,
                "gross_pnl_usd": 0.0, "total_fees_usd": 0.0,
                "expectancy_usd": 0.0, "expectancy_bp": 0.0,
                "profit_factor": 0.0,
            }
            continue
        net = trades[net_col]
        wins = net[net > 0]
        gross_win = float(wins.sum())
        gross_loss = float(-net[net <= 0].sum())
        out[model] = {
            "trades": int(len(trades)),
            "win_rate": float(len(wins) / len(trades)),
            "net_pnl_usd": float(net.sum()),
            "gross_pnl_usd": float(trades["gross_pnl"].sum()),
            "total_fees_usd": float(trades[fee_col].sum()),
            "expectancy_usd": float(net.mean()),
            "expectancy_bp": float((net / trades["entry_notional"] * 10_000).mean()),
            "profit_factor": float(gross_win / gross_loss) if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0),
        }
    return out


def _row(label: str, m: dict) -> str:
    return (
        f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
        f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
        f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
        f"expectancy=${m['expectancy_usd']:.2f} ({m['expectancy_bp']:.1f}bp)"
    )


def main() -> None:
    out = {
        "window": {"start_ms": START_MS, "end_ms": END_MS},
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% adverse-selection haircut/side = 9bp RT (PRIMARY)",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
            "naive": "maker fee only 0.015%/side = 3bp RT",
        },
        "results": {},
    }

    for mode in FILL_MODES:
        runs = {}
        for coin in COINS:
            df = load_coin(coin)
            df = indicators.add_indicators(df)
            df = signals.add_signals(df)
            res = engine.run_engine(df, fill_mode=mode)
            runs[coin] = res
            m = res["metrics"]["haircut"]
            print(
                f"{mode} {coin}: posted={res['n_posted']} filled={res['n_filled']} "
                f"expired={res['n_expired']} fill_rate={100 * res['fill_rate']:.1f}% "
                + _row("", m).lstrip(": ")
                + f" sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}%"
            )
            out["results"].setdefault(mode, {})[coin] = {
                "bars": len(df),
                "n_posted": res["n_posted"],
                "n_filled": res["n_filled"],
                "n_expired": res["n_expired"],
                "fill_rate": res["fill_rate"],
                "metrics": res["metrics"],
            }
        combined = _combined_metrics(runs)
        out["results"][mode]["combined"] = combined
        print(
            f"{mode} COMBINED: posted={combined['n_posted']} filled={combined['n_filled']} "
            f"fill_rate={100 * combined['fill_rate']:.1f}% "
            f"sharpe(haircut)={combined['sharpe_haircut']:.2f} "
            f"maxDD(haircut)={combined['max_dd_pct_haircut']:.1f}%"
        )
        for model in risk.COST_MODELS:
            print(_row(f"{mode} COMBINED [{model}]", combined[model]))

    # ---- gate (trade-through mode, haircut primary) ----
    tt = out["results"]["trade_through"]["combined"]
    h = tt["haircut"]
    tk = tt["taker"]
    gate = {
        "pf_haircut": h["profit_factor"],
        "pf_gt_1.2": bool(h["profit_factor"] > 1.2),
        "trades": h["trades"],
        "trades_gte_50": bool(h["trades"] >= 50),
        "expectancy_bp_taker": tk["expectancy_bp"],
        "expectancy_bp_taker_gt_15": bool(tk["expectancy_bp"] > 15),
        "passes": bool(h["profit_factor"] > 1.2 and h["trades"] >= 50 and tk["expectancy_bp"] > 15),
    }
    # Falsification check: if touch-fill passes the gate while
    # trade-through fails it, the edge was a fill artefact.
    touch = out["results"]["touch"]["combined"]
    gate["touch_pf_haircut"] = touch["haircut"]["profit_factor"]
    gate["touch_trades"] = touch["haircut"]["trades"]
    gate["touch_expectancy_bp_taker"] = touch["taker"]["expectancy_bp"]
    gate["touch_passes_gate"] = bool(
        touch["haircut"]["profit_factor"] > 1.2
        and touch["haircut"]["trades"] >= 50
        and touch["taker"]["expectancy_bp"] > 15
    )
    gate["fill_artefact"] = bool(gate["touch_passes_gate"] and not gate["passes"])
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE trade-through: PF={h['profit_factor']:.2f} trades={h['trades']} "
          f"exp_taker={tk['expectancy_bp']:.1f}bp passes={gate['passes']}")
    print(f"GATE touch: PF={touch['haircut']['profit_factor']:.2f} trades={touch['haircut']['trades']} "
          f"exp_taker={touch['taker']['expectancy_bp']:.1f}bp passes={gate['touch_passes_gate']} "
          f"fill_artefact={gate['fill_artefact']}")

    results_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(results_path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {results_path}")
    print("JSON:" + json.dumps(out, default=str))


if __name__ == "__main__":
    main()
