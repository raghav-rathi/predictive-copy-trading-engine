"""Runner for maker_fill_simulation (batch 64).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797170400000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), pools every closed trade, and replays each entry as a
post-only (ALO) limit at the signal-bar close: fill only if a bar
within K=4 bars (starting with the entry bar) trades strictly
through the limit. Filled/missed partition the same trades — never
double-counted.

Gate (CALIBRATION.md, pre-registered, haircut primary): PASS only
if fill rate >= 60% AND filled-book expectancy >= 70% of baseline
expectancy.

Usage (from repo root):
    python3 strategies/maker_fill_simulation/run_maker_fill_simulation.py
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
from strategies.maker_fill_simulation import maker_fill as mf
from strategies.maker_fill_simulation import risk as cfg
from strategies.winner_placebo.placebo import combine_results

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators, "signals": dowe_sig.add_signals,
        "risk_haircut": cfg.RISK_DOWE_HAIRCUT,
        "risk_taker": cfg.RISK_DOWE_TAKER, "warmup": cfg.WARMUP_DOWE,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators, "signals": hammer_sig.add_signals,
        "risk_haircut": cfg.RISK_HAMMER_HAIRCUT,
        "risk_taker": cfg.RISK_HAMMER_TAKER, "warmup": cfg.WARMUP_HAMMER,
    },
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= cfg.START_MS) & (df["t"] < cfg.END_MS)].reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"expectancy=${m['expectancy_usd']:.2f}")


def main() -> None:
    frames, candles, bars = {}, {}, {}
    for coin in cfg.COINS:
        raw = load_coin(coin)
        candles[coin] = raw
        bars[coin] = int(len(raw))
        for slug, u in UNDERLYINGS.items():
            df = u["signals"](u["indicators"](raw.copy()))
            for col in SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={bars[c]}" for c in cfg.COINS))

    def run_book(model: str):
        """(per-slug combined, grand combined, pooled tagged trades)."""
        per_slug, all_pairs, trade_frames = {}, [], []
        for slug, u in UNDERLYINGS.items():
            pairs = []
            for coin in cfg.COINS:
                df = frames[(slug, coin)]
                risk = u["risk_haircut"] if model == "haircut" else u["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=u["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
                if len(res.trades):
                    tr = res.trades.copy()
                    tr["underlying"] = slug
                    tr["coin"] = coin
                    trade_frames.append(tr)
            per_slug[slug] = combine_results(pairs)
            all_pairs.extend(pairs)
        pooled = (pd.concat(trade_frames, ignore_index=True)
                  if trade_frames else pd.DataFrame(
                      columns=["underlying", "coin", "net_pnl",
                               "gross_pnl", "fees_usd"]))
        return per_slug, combine_results(all_pairs), pooled

    out = {
        "window": {"start_ms": cfg.START_MS, "end_ms": cfg.END_MS},
        "bars": bars,
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "fill_model": {
            "limit": "signal-bar close (bar before baseline entry bar)",
            "k_bars": cfg.K_BARS,
            "rule": "fill only on strict trade-through within K bars "
                    "starting with the entry bar (long low < limit, "
                    "short high > limit); touch does not fill",
            "filled_pnl": "baseline exit/qty/fees kept; gross adjusted "
                          "for entry-price difference (limit vs entry)",
        },
        "diagnostic_note": ("Filled/missed partition the same baseline "
                            "closed trades; filled book is a subset, not "
                            "independent capital. Never double-count."),
        "books": {},
    }

    for model in ("haircut", "taker"):
        per_slug, grand, trades = run_book(model)
        annotated = mf.simulate_fills(trades, candles, k_bars=cfg.K_BARS)
        summary = mf.summarize(annotated)
        by_slug = {}
        for slug in UNDERLYINGS:
            sub = annotated[annotated["underlying"] == slug]
            by_slug[slug] = mf.summarize(sub)
        by_side = {}
        for side in ("long", "short"):
            sub = annotated[annotated["side"] == side]
            by_side[side] = mf.summarize(sub)
        out["books"][model] = {
            "per_slug": per_slug, "combined": grand,
            "fill_summary": summary, "by_underlying": by_slug,
            "by_side": by_side,
        }
        for slug in UNDERLYINGS:
            print(_row(f"{model} {slug} COMBINED", per_slug[slug])
                  + f" sharpe={per_slug[slug]['sharpe']:.2f} "
                    f"maxDD={per_slug[slug]['max_dd_pct']:.1f}%")
        print(_row(f"{model} BOTH COMBINED", grand)
              + f" sharpe={grand['sharpe']:.2f} maxDD={grand['max_dd_pct']:.1f}%")
        print(_row(f"{model} FILLED BOOK (adj)", summary["filled_book"]))
        print(_row(f"{model} FILLED @baseline px",
                   summary["filled_at_baseline_prices"]))
        print(_row(f"{model} MISSED @baseline px",
                   summary["missed_at_baseline_prices"]))
        print(f"{model} fill_rate={100 * summary['fill_rate']:.1f}% "
              f"({summary['filled_trades']}/{summary['baseline']['trades']}) "
              f"delay_counts={summary['fill_delay_bars_counts']} "
              f"fills_after_exit={summary['fills_after_baseline_exit']} "
              f"improvement=${summary['entry_price_improvement_usd']:.2f} "
              f"selection_gap_exp=${summary['selection_gap_expectancy_usd']:.2f} "
              f"exp_ratio={summary['expectancy_ratio_filled_vs_baseline']:.3f} "
              f"partition_exact={summary['partition_check']['partitions_exactly']}")
        for slug in UNDERLYINGS:
            s = by_slug[slug]
            print(f"{model} {slug}: fill_rate={100 * s['fill_rate']:.1f}% "
                  f"filled_net=${s['filled_book']['net_pnl_usd']:.2f} "
                  f"filled_exp=${s['filled_book']['expectancy_usd']:.2f} "
                  f"missed_exp=${s['missed_at_baseline_prices']['expectancy_usd']:.2f}")
        for side in ("long", "short"):
            s = by_side[side]
            print(f"{model} {side}: fill_rate={100 * s['fill_rate']:.1f}% "
                  f"({s['filled_trades']}/{s['baseline']['trades']}) "
                  f"filled_net=${s['filled_book']['net_pnl_usd']:.2f} "
                  f"filled_exp=${s['filled_book']['expectancy_usd']:.2f} "
                  f"missed_exp=${s['missed_at_baseline_prices']['expectancy_usd']:.2f}")
        if model == "haircut":
            gate = mf.evaluate_gate(summary)
            out["gate"] = gate
            out["verdict"] = "PASS" if gate["passes"] else "FAIL"

    gate = out["gate"]
    print(f"GATE (haircut): fill_rate={100 * gate['fill_rate']:.1f}% "
          f"(>=60%: {gate['fill_rate_ok']}) "
          f"exp_ratio={gate['expectancy_ratio_filled_vs_baseline']:.3f} "
          f"(>=0.70: {gate['expectancy_ok']}) verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
