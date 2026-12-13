"""Runner for winner_correlation_gate (batch 64). Paper only.

Winners (day_of_week_effect, hammer) on data/candles/{BTC,ETH,HYPE}_1h.csv,
t in [1773525600000, 1797170400000), maker-haircut 9bp RT primary
(taker 11bp sensitivity): ungated vs low-correlation (diversified) gated rerun,
plus diagnostic allowed/vetoed split of the ungated haircut trades.

Gate (CALIBRATION.md, pre-registered, haircut primary): PASS only
if gated expectancy > ungated expectancy AND gated net >= 50% of
ungated net.

Usage (from repo root): python3 strategies/winner_correlation_gate/run_winner_correlation_gate.py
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
from strategies.winner_correlation_gate import regime as rg
from strategies.winner_correlation_gate import risk as gate_risk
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
    frames, masks = {}, {}
    raw_by_coin = {coin: load_coin(coin) for coin in rg.COINS}
    rho, median, keep = rg.correlation_gate(raw_by_coin)
    dist = rg.rho_distribution(rho)
    regime_stats = {
        "bars": {coin: int(len(raw_by_coin[coin])) for coin in rg.COINS},
        "rho_distribution_shifted": dist,
        "rho_last": float(rho.dropna().iloc[-1]) if rho.notna().any() else None,
        "expanding_median_last": (float(median.dropna().iloc[-1])
                                  if median.notna().any() else None),
        "allowed_bars_global": int(keep.sum()),
        "vetoed_bars_global": int(len(keep) - keep.sum()),
        "allowed_frac_global": float(keep.mean()),
        "warmup_vetoed_bars_global": int(median.isna().sum()),
    }
    for coin in rg.COINS:
        raw = raw_by_coin[coin]
        masks[coin] = rg.mask_for_times(keep, raw["t"].to_numpy())
        regime_stats[f"allowed_bars_{coin}"] = int(masks[coin].sum())
        for slug, cfg in UNDERLYINGS.items():
            df = cfg["signals"](cfg["indicators"](raw.copy()))
            for col in rg.SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={regime_stats['bars'][c]}" for c in rg.COINS))
    print(f"RHO shifted: n={dist['n']} mean={dist['mean']:.3f} std={dist['std']:.3f} "
          f"min={dist['min']:.3f} p10={dist['p10']:.3f} p25={dist['p25']:.3f} "
          f"median={dist['median']:.3f} p75={dist['p75']:.3f} p90={dist['p90']:.3f} "
          f"max={dist['max']:.3f} frac>0.5={100*dist['frac_above_0p5']:.1f}%")
    print(f"CORR GATE: allowed={regime_stats['allowed_bars_global']} "
          f"vetoed={regime_stats['vetoed_bars_global']} "
          f"warmup_vetoed={regime_stats['warmup_vetoed_bars_global']} "
          f"allowed_frac={100*regime_stats['allowed_frac_global']:.1f}% "
          f"rho_last={regime_stats['rho_last']:.3f} "
          f"exp_median_last={regime_stats['expanding_median_last']:.3f}")
    def run_book(model: str, gated: bool):
        per_slug, all_pairs, trade_frames = {}, [], []
        for slug, cfg in UNDERLYINGS.items():
            pairs = []
            for coin in rg.COINS:
                df = frames[(slug, coin)]
                if gated:
                    df = rg.apply_entry_gate(df, masks[coin])
                risk = cfg["risk_haircut"] if model == "haircut" else cfg["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=cfg["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
                if len(res.trades):
                    tr = res.trades.copy()
                    tr["underlying"], tr["coin"] = slug, coin
                    tr["regime"] = rg.entry_regime_labels(
                        tr, df["t"].to_numpy(), masks[coin]).to_numpy()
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
        "regime_definition": ("allowed = shifted mean pairwise 168h rho < expanding "
                              "median of shifted rho; warmup vetoed"),
        "diagnostic_note": ("allowed/vetoed split partitions ungated haircut "
                            "trades (diagnostic, not double-counted); gated "
                            "book is a separate rerun."),
        "regime_stats": regime_stats, "books": {},
    }
    ungated_trades = None
    for model in ("haircut", "taker"):
        out["books"][model] = {}
        for gated in (False, True):
            label = "gated" if gated else "ungated"
            per_slug, grand, trades = run_book(model, gated)
            out["books"][model][label] = {**per_slug, "combined": grand}
            if model == "haircut" and not gated:
                ungated_trades = trades
            for slug in UNDERLYINGS:
                print(_row(f"{label.upper()} {model} {slug} COMBINED", per_slug[slug]))
            print(_row(f"{label.upper()} {model} BOTH COMBINED", grand))

    out["ungated_regime_split"] = {
        "combined": rg.regime_split(ungated_trades),
        "by_underlying": {slug: rg.regime_split(
            ungated_trades[ungated_trades["underlying"] == slug]) for slug in UNDERLYINGS},
        "by_coin": {coin: rg.regime_split(
            ungated_trades[ungated_trades["coin"] == coin]) for coin in rg.COINS},
        "by_side": {side: rg.regime_split(
            ungated_trades[ungated_trades["side"] == side]) for side in ("long", "short")},
    }
    for name, split in [("combined", out["ungated_regime_split"]["combined"])] + \
            list(out["ungated_regime_split"]["by_underlying"].items()):
        for label, m in split.items():
            print(f"SPLIT {name} {label}: trades={m['trades']} "
                  f"win%={100*m['win_rate']:.1f} net=${m['net_pnl_usd']:.2f} "
                  f"gross=${m['gross_pnl_usd']:.2f} fees=${m['total_fees_usd']:.2f} "
                  f"PF={m['profit_factor']:.2f} expectancy=${m['expectancy_usd']:.2f}")

    ungated = out["books"]["haircut"]["ungated"]["combined"]
    gated = out["books"]["haircut"]["gated"]["combined"]
    gate = rg.evaluate_gate(gated, ungated)
    out["gate"], out["verdict"] = gate, ("PASS" if gate["passes"] else "FAIL")
    print(f"GATE: gated_exp=${gated['expectancy_usd']:.2f} vs "
          f"ungated_exp=${ungated['expectancy_usd']:.2f} "
          f"(>: {gate['gated_expectancy_gt_ungated']}) "
          f"net_retention={100*gate['net_retention']:.1f}% "
          f"(>=50%: {gate['net_retention_ge_50pct']}) "
          f"trade_retention={100*gate['trade_retention']:.1f}% "
          f"gated_trades={gated['trades']} verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
