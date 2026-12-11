"""Runner for volatility_regime_gate (batch 62).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1796997600000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), in two books:

- ungated: winners as-is;
- gated: entry signals masked to low-vol signal bars only, where
  low-vol = ATR%(14) <= per-coin EXPANDING median of ATR%(14)
  (causal, no lookahead; regime read on the signal bar, the last
  completed bar before entry executes at the next open).

Plus a diagnostic split of the ungated closed trades by entry
regime (low vs high expectancy/PF/net). The split partitions the
ungated trades — diagnostic only, never double-counted; the gated
book is a separate rerun whose occupancy/sizing re-compound, so
it is not identical to the low-vol slice.

Gate (CALIBRATION.md, pre-registered): PASS only if gated
expectancy > ungated expectancy AND gated retains >= 50% of
ungated net with >= 40% of ungated trades. Two-sided: if high-vol
entries are better, that is reported as-is and the gate fails.

Usage (from repo root):
    python3 strategies/volatility_regime_gate/run_volatility_regime_gate.py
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
from strategies.volatility_regime_gate import regime as rg
from strategies.volatility_regime_gate import risk as gate_risk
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
    # Signal frames per (slug, coin); regime mask per coin (ATR% is a
    # property of the coin's bars, identical for both underlyings).
    frames, low_masks, atr_stats = {}, {}, {}
    for coin in rg.COINS:
        raw = load_coin(coin)
        low_masks[coin] = rg.low_vol_mask(raw)
        pct = rg.atr_pct(raw)
        atr_stats[coin] = {
            "bars": int(len(raw)),
            "low_vol_bars": int(low_masks[coin].sum()),
            "low_vol_bar_frac": float(low_masks[coin].mean()),
            "atr_pct_median": float(pct.median()),
            "atr_pct_mean": float(pct.mean()),
        }
        for slug, cfg in UNDERLYINGS.items():
            df = cfg["signals"](cfg["indicators"](raw.copy()))
            for col in rg.SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={atr_stats[c]['bars']}" for c in rg.COINS))
    for coin in rg.COINS:
        s = atr_stats[coin]
        print(f"REGIME {coin}: low_vol_bars={s['low_vol_bars']}/{s['bars']} "
              f"({100 * s['low_vol_bar_frac']:.1f}%) "
              f"atr_pct_median={s['atr_pct_median']:.3f}% "
              f"atr_pct_mean={s['atr_pct_mean']:.3f}%")

    def run_book(model: str, gated: bool):
        """Returns (per-slug combined, grand combined, pooled trades)."""
        per_slug, all_pairs, trade_frames = {}, [], []
        for slug, cfg in UNDERLYINGS.items():
            pairs = []
            for coin in rg.COINS:
                df = frames[(slug, coin)]
                if gated:
                    df = rg.apply_entry_gate(df, low_masks[coin])
                risk = cfg["risk_haircut"] if model == "haircut" else cfg["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=cfg["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
                if len(res.trades):
                    tr = res.trades.copy()
                    tr["underlying"] = slug
                    tr["coin"] = coin
                    tr["regime"] = rg.entry_regime_labels(
                        tr, df["t"].to_numpy(), low_masks[coin]).to_numpy()
                    trade_frames.append(tr)
            per_slug[slug] = combine_results(pairs)
            all_pairs.extend(pairs)
        pooled = (pd.concat(trade_frames, ignore_index=True)
                  if trade_frames else pd.DataFrame())
        return per_slug, combine_results(all_pairs), pooled

    out = {
        "window": {"start_ms": rg.START_MS, "end_ms": rg.END_MS},
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "regime_definition": ("low = ATR%(14) <= per-coin expanding median "
                              "of ATR%(14) on the signal bar (causal)"),
        "diagnostic_note": ("The low/high split partitions the ungated "
                            "haircut trades (diagnostic, not double-counted); "
                            "the gated book is a separate rerun."),
        "atr_stats": atr_stats,
        "books": {},
    }

    ungated_trades = None
    for model in ("haircut", "taker"):
        out["books"][model] = {}
        for gated in (False, True):
            label = "gated_low_vol" if gated else "ungated"
            per_slug, grand, trades = run_book(model, gated)
            out["books"][model][label] = {**per_slug, "combined": grand}
            if model == "haircut" and not gated:
                ungated_trades = trades
            for slug in UNDERLYINGS:
                print(_row(f"{label.upper()} {model} {slug} COMBINED",
                           per_slug[slug]))
            print(_row(f"{label.upper()} {model} BOTH COMBINED", grand))

    # ---- diagnostic split of ungated haircut trades by entry regime ----
    out["ungated_regime_split"] = {
        "combined": rg.regime_split(ungated_trades),
        "by_underlying": {
            slug: rg.regime_split(ungated_trades[ungated_trades["underlying"] == slug])
            for slug in UNDERLYINGS
        },
        "by_coin": {
            coin: rg.regime_split(ungated_trades[ungated_trades["coin"] == coin])
            for coin in rg.COINS
        },
    }
    for scope in ("combined",):
        for label, m in out["ungated_regime_split"][scope].items():
            print(f"SPLIT {scope} {label}-vol entries: trades={m['trades']} "
                  f"win%={100 * m['win_rate']:.1f} net=${m['net_pnl_usd']:.2f} "
                  f"gross=${m['gross_pnl_usd']:.2f} fees=${m['total_fees_usd']:.2f} "
                  f"PF={m['profit_factor']:.2f} expectancy=${m['expectancy_usd']:.2f}")
    for slug in UNDERLYINGS:
        for label, m in out["ungated_regime_split"]["by_underlying"][slug].items():
            print(f"SPLIT {slug} {label}-vol entries: trades={m['trades']} "
                  f"net=${m['net_pnl_usd']:.2f} PF={m['profit_factor']:.2f} "
                  f"expectancy=${m['expectancy_usd']:.2f}")

    # ---- gate (haircut primary) ----
    ungated = out["books"]["haircut"]["ungated"]["combined"]
    gated = out["books"]["haircut"]["gated_low_vol"]["combined"]
    gate = rg.evaluate_gate(gated, ungated)
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE: gated_exp=${gated['expectancy_usd']:.2f} vs "
          f"ungated_exp=${ungated['expectancy_usd']:.2f} "
          f"(>: {gate['gated_expectancy_gt_ungated']}) "
          f"net_retention={100 * gate['net_retention']:.1f}% "
          f"(>=50%: {gate['net_retention_ge_50pct']}) "
          f"trade_retention={100 * gate['trade_retention']:.1f}% "
          f"(>=40%: {gate['trade_retention_ge_40pct']}) "
          f"verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
