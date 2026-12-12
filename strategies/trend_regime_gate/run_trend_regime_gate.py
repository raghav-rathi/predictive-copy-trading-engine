"""Runner for trend_regime_gate (batch 63). Paper only.

Winners (day_of_week_effect, hammer) on data/candles/{BTC,ETH,HYPE}_1h.csv,
t in [1773525600000, 1797084000000), maker-haircut 9bp RT primary
(taker 11bp sensitivity): ungated vs EMA(200)-aligned gated rerun,
plus diagnostic aligned/anti split of the ungated haircut trades.

Usage (repo root): python3 strategies/trend_regime_gate/run_trend_regime_gate.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig
from strategies.trend_regime_gate import regime as rg
from strategies.trend_regime_gate import risk as gate_risk
from strategies.winner_placebo.placebo import combine_results

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators, "signals": dowe_sig.add_signals,
        "risk_haircut": gate_risk.RISK_DOWE_HAIRCUT,
        "risk_taker": gate_risk.RISK_DOWE_TAKER, "warmup": gate_risk.WARMUP_DOWE,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators, "signals": hammer_sig.add_signals,
        "risk_haircut": gate_risk.RISK_HAMMER_HAIRCUT,
        "risk_taker": gate_risk.RISK_HAMMER_TAKER, "warmup": gate_risk.WARMUP_HAMMER,
    },
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= rg.START_MS) & (df["t"] < rg.END_MS)].reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}% "
            f"expectancy=${m['expectancy_usd']:.2f}")


def main() -> None:
    frames, masks, trend_stats = {}, {}, {}
    for coin in rg.COINS:
        raw = load_coin(coin)
        above, below = rg.trend_masks(raw)
        masks[coin] = (above, below)
        trend_stats[coin] = {
            "bars": int(len(raw)),
            "above_bars": int(above.sum()), "below_bars": int(below.sum()),
            "warmup_bars": int(len(raw) - above.sum() - below.sum()),
            "above_frac_classified": float(above.sum() / max(1, above.sum() + below.sum())),
        }
        for slug, cfg in UNDERLYINGS.items():
            df = cfg["signals"](cfg["indicators"](raw.copy()))
            for col in rg.SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={trend_stats[c]['bars']}" for c in rg.COINS))
    for coin in rg.COINS:
        s = trend_stats[coin]
        print(f"TREND {coin}: above={s['above_bars']} below={s['below_bars']} "
              f"warmup={s['warmup_bars']} above_frac={100*s['above_frac_classified']:.1f}%")

    def run_book(model: str, gated: bool):
        per_slug, all_pairs, trade_frames = {}, [], []
        for slug, cfg in UNDERLYINGS.items():
            pairs = []
            for coin in rg.COINS:
                df = frames[(slug, coin)]
                if gated:
                    df = rg.apply_trend_gate(df, *masks[coin])
                risk = cfg["risk_haircut"] if model == "haircut" else cfg["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=cfg["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
                if len(res.trades):
                    tr = res.trades.copy()
                    tr["underlying"], tr["coin"] = slug, coin
                    tr["regime"] = rg.entry_alignment_labels(
                        tr, df["t"].to_numpy(), *masks[coin]).to_numpy()
                    trade_frames.append(tr)
            per_slug[slug] = combine_results(pairs)
            all_pairs.extend(pairs)
        pooled = pd.concat(trade_frames, ignore_index=True) if trade_frames else pd.DataFrame()
        return per_slug, combine_results(all_pairs), pooled

    out = {
        "window": {"start_ms": rg.START_MS, "end_ms": rg.END_MS},
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "regime_definition": ("aligned = long with signal-bar close > EMA(200) "
                              "or short with close < EMA(200), causal"),
        "diagnostic_note": ("aligned/anti split partitions ungated haircut "
                            "trades (diagnostic, not double-counted); gated "
                            "book is a separate rerun."),
        "trend_stats": trend_stats, "books": {},
    }
    ungated_trades = None
    for model in ("haircut", "taker"):
        out["books"][model] = {}
        for gated in (False, True):
            label = "gated_aligned" if gated else "ungated"
            per_slug, grand, trades = run_book(model, gated)
            out["books"][model][label] = {**per_slug, "combined": grand}
            if model == "haircut" and not gated:
                ungated_trades = trades
            for slug in UNDERLYINGS:
                print(_row(f"{label.upper()} {model} {slug} COMBINED", per_slug[slug]))
            print(_row(f"{label.upper()} {model} BOTH COMBINED", grand))

    out["ungated_alignment_split"] = {
        "combined": rg.alignment_split(ungated_trades),
        "by_underlying": {slug: rg.alignment_split(
            ungated_trades[ungated_trades["underlying"] == slug]) for slug in UNDERLYINGS},
        "by_coin": {coin: rg.alignment_split(
            ungated_trades[ungated_trades["coin"] == coin]) for coin in rg.COINS},
        "by_side": {side: rg.alignment_split(
            ungated_trades[ungated_trades["side"] == side]) for side in ("long", "short")},
    }
    for scope, groups in (("combined", {"combined": out["ungated_alignment_split"]["combined"]}),
                          ("by_underlying", out["ungated_alignment_split"]["by_underlying"])):
        for name, split in groups.items():
            for label, m in split.items():
                print(f"SPLIT {name} {label}: trades={m['trades']} "
                      f"win%={100*m['win_rate']:.1f} net=${m['net_pnl_usd']:.2f} "
                      f"gross=${m['gross_pnl_usd']:.2f} fees=${m['total_fees_usd']:.2f} "
                      f"PF={m['profit_factor']:.2f} expectancy=${m['expectancy_usd']:.2f}")

    ungated = out["books"]["haircut"]["ungated"]["combined"]
    gated = out["books"]["haircut"]["gated_aligned"]["combined"]
    gate = rg.evaluate_gate(gated, ungated)
    out["gate"], out["verdict"] = gate, ("PASS" if gate["passes"] else "FAIL")
    print(f"GATE: gated_exp=${gated['expectancy_usd']:.2f} vs "
          f"ungated_exp=${ungated['expectancy_usd']:.2f} "
          f"(>: {gate['gated_expectancy_gt_ungated']}) "
          f"net_retention={100*gate['net_retention']:.1f}% "
          f"(>=50%: {gate['net_retention_ge_50pct']}) "
          f"trade_retention={100*gate['trade_retention']:.1f}% "
          f"(>=40%: {gate['trade_retention_ge_40pct']}) verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
