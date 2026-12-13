"""Runner for winner_tail_risk (batch 64). Paper only.

Loads data/candles/{BTC,ETH,HYPE}_1h.csv, window
t in [1773525600000, 1797170400000), runs dow+hammer under
maker-haircut 9bp RT (primary) and taker 11bp (sensitivity),
pools closed trades + pooled equity (combine_results), and
reports tail anatomy. Diagnostic on one trade set; the two cost
models are alternative accountings of the same signals — never
added together.

Usage (repo root): python3 strategies/winner_tail_risk/run_winner_tail_risk.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig
from strategies.winner_placebo.placebo import combine_results
from strategies.winner_tail_risk import risk as cfg
from strategies.winner_tail_risk import tail_risk as tr

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")
UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators, "signals": dowe_sig.add_signals,
        "risk_haircut": cfg.RISK_DOWE_HAIRCUT, "risk_taker": cfg.RISK_DOWE_TAKER,
        "warmup": cfg.WARMUP_DOWE},
    "hammer": {
        "indicators": hammer_ind.add_indicators,
        "signals": hammer_sig.add_signals,
        "risk_haircut": cfg.RISK_HAMMER_HAIRCUT,
        "risk_taker": cfg.RISK_HAMMER_TAKER, "warmup": cfg.WARMUP_HAMMER},
}


def load_coin(coin: str) -> pd.DataFrame:
    df = pd.read_csv(os.path.join(REPO_ROOT, "data", "candles",
                                  f"{coin}_1h.csv"))
    df = df.drop_duplicates("t", keep="first").sort_values("t")
    return df[(df["t"] >= cfg.START_MS)
              & (df["t"] < cfg.END_MS)].reset_index(drop=True)


def pooled_equity(pairs):
    """Sum sub-book equity on union timestamps (as combine_results)."""
    curves = []
    for t, res in pairs:
        eq = res.equity.copy()
        eq.index = np.asarray(t)
        curves.append(eq)
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(10_000.0)
    return summed.index.to_numpy(np.int64), summed.to_numpy(float)


def main() -> None:
    frames, bars = {}, {}
    for coin in cfg.COINS:
        raw = load_coin(coin)
        bars[coin] = int(len(raw))
        for slug, u in UNDERLYINGS.items():
            df = u["signals"](u["indicators"](raw.copy()))
            for col in SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={bars[c]}" for c in cfg.COINS))

    out = {"window": {"start_ms": cfg.START_MS, "end_ms_exclusive": cfg.END_MS},
           "bars": bars,
           "cost_models": {
               "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
               "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT"},
           "diagnostic_note": "Tail stats describe the same pooled "
                              "dow+hammer trades under two cost accountings; "
                              "never double-count.",
           "books": {}}
    for model in ("haircut", "taker"):
        pairs, trade_frames, per_slug_pairs = [], [], {}
        for slug, u in UNDERLYINGS.items():
            per_slug_pairs[slug] = []
            for coin in cfg.COINS:
                df = frames[(slug, coin)]
                risk = u["risk_haircut"] if model == "haircut" else u["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=u["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
                per_slug_pairs[slug].append((df["t"].to_numpy(), res))
                if len(res.trades):
                    t_ = res.trades.copy()
                    t_["underlying"], t_["coin"] = slug, coin
                    trade_frames.append(t_)
        trades = pd.concat(trade_frames, ignore_index=True)
        combined = combine_results(pairs)
        tail = tr.trade_tail(trades)
        t_ms, eq = pooled_equity(pairs)
        daily = tr.daily_equity_stats(t_ms, eq, trades)
        per_slug = {s: tr.trade_tail(trades[trades["underlying"] == s])
                    for s in UNDERLYINGS}
        out["books"][model] = {"combined": combined, "tail": tail,
                               "daily": daily, "per_slug_tail": per_slug}
        print(f"{model} COMBINED trades={combined['trades']} "
              f"win%={100*combined['win_rate']:.1f} "
              f"gross=${combined['gross_pnl_usd']:.2f} "
              f"fees=${combined['total_fees_usd']:.2f} "
              f"net=${combined['net_pnl_usd']:.2f} PF={combined['profit_factor']:.2f} "
              f"sharpe={combined['sharpe']:.2f} maxDD={combined['max_dd_pct']:.1f}% "
              f"expectancy=${tail['expectancy_usd']:.2f}")
        print(f"{model} TAIL worst10=${tail['worst10']['worst_k_loss_usd']:.2f} "
              f"share={100*tail['worst10']['share']:.1f}% of gross losses "
              f"${tail['worst10']['gross_loss_usd']:.2f} "
              f"CVaR95=${tail['cvar95']['cvar_usd']:.2f} (k={tail['cvar95']['k']}) "
              f"CVaR99=${tail['cvar99']['cvar_usd']:.2f} (k={tail['cvar99']['k']}) "
              f"worst=${tail['worst10']['worst_trade_usd']:.2f} "
              f"best=${tail['worst10']['best_trade_usd']:.2f} "
              f"skew={tail['skew']:.2f} exKurt={tail['excess_kurtosis']:.2f} "
              f"std=${tail['std_usd']:.2f} median=${tail['median_trade_usd']:.2f}")
        print(f"{model} DAILY days={daily['days']} "
              f"maxDayLoss=${daily['max_single_day_loss_usd']:.2f} "
              f"({daily['max_single_day_loss_pct']:.2f}%, "
              f"{daily['max_single_day_loss_date']}) "
              f"worstExitDay=${daily['worst_exit_day_realised_usd']:.2f} "
              f"({daily['worst_exit_day_date']}) "
              f"downDevAnn={100*daily['downside_deviation_annualised']:.1f}% "
              f"sortino={daily['sortino_annualised']:.2f} "
              f"gainToPain={daily['gain_to_pain']:.2f} "
              f"posDays={100*daily['positive_day_share']:.1f}%")
        for s in UNDERLYINGS:
            p = per_slug[s]
            print(f"{model} SLUG {s} trades={p['trades']} "
                  f"net=${p['net_pnl_usd']:.2f} exp=${p['expectancy_usd']:.2f} "
                  f"CVaR95=${p['cvar95']['cvar_usd']:.2f} "
                  f"worst10share={100*p['worst10']['share']:.1f}% "
                  f"skew={p['skew']:.2f}")
        if model == "haircut":
            gate = tr.evaluate_gate(tail, cfg.GATE_CVAR95_MULT,
                                    cfg.GATE_WORST10_SHARE_MAX)
            out["gate"], out["verdict"] = gate, "PASS" if gate["passes"] else "FAIL"
    g = out["gate"]
    print(f"GATE (haircut): CVaR95=${g['cvar95_usd']:.2f} > "
          f"-3xExp=${g['cvar95_floor_usd']:.2f}: "
          f"{g['cvar95_gt_minus_3x_expectancy']} | worst10share="
          f"{100*g['worst10_share_of_gross_losses']:.1f}% < 40%: "
          f"{g['worst10_share_lt_40pct']} | verdict={out['verdict']}")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
