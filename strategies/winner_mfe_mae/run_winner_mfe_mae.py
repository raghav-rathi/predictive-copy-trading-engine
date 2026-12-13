"""Runner for winner_mfe_mae (batch 64).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797170400000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), pools every closed trade, and measures each trade's
MFE/MAE excursion on 1h bars entry->exit inclusive, capture ratio,
give-back, and winner-vs-loser MAE. Diagnostic of one trade set —
never double-counted; counted print is the winner book once.

Gate (CALIBRATION.md, pre-registered, haircut primary): PASS only
if median capture ratio >= 0.35 AND median winner MAE > -60bp.

Usage (from repo root):
    python3 strategies/winner_mfe_mae/run_winner_mfe_mae.py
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
from strategies.winner_mfe_mae import mfe_mae as mm
from strategies.winner_mfe_mae import risk as cfg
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


def _fmt(x, spec=".2f"):
    return "n/a" if x is None else format(x, spec)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"expectancy=${m['expectancy_usd']:.2f}")


def _exc_row(label: str, s: dict) -> str:
    return (f"{label}: n={s['trades']} win%={100 * s['win_rate']:.1f} "
            f"net=${s['net_pnl_usd']:.2f} gross=${s['gross_pnl_usd']:.2f} "
            f"medMFE={_fmt(s['mfe_bp']['median'], '.1f')}bp "
            f"medMAE={_fmt(s['mae_bp']['median'], '.1f')}bp "
            f"medCapture={_fmt(s['capture_ratio']['median'], '.3f')} "
            f"medGiveback=${_fmt(s['giveback_usd']['median'])} "
            f"ever+50={100 * s['pct_ever_plus_50bp']:.1f}% "
            f"ever-50={100 * s['pct_ever_minus_50bp']:.1f}% "
            f"medBars={_fmt(s['median_bars_walked'], '.0f')}")


def main() -> None:
    frames, bars, raw_by_coin = {}, {}, {}
    for coin in cfg.COINS:
        raw = load_coin(coin)
        raw_by_coin[coin] = raw
        bars[coin] = int(len(raw))
        for slug, u in UNDERLYINGS.items():
            df = u["signals"](u["indicators"](raw.copy()))
            for col in SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={bars[c]}" for c in cfg.COINS))

    def run_book(model: str):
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
                      columns=["underlying", "coin", "side", "entry_t",
                               "exit_t", "entry_px", "qty", "net_pnl",
                               "gross_pnl", "fees_usd"]))
        return per_slug, combine_results(all_pairs), pooled

    out = {
        "window": {"start_ms": cfg.START_MS, "end_ms": cfg.END_MS},
        "bars": bars,
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "diagnostic_note": ("Excursion anatomy of the same pooled closed "
                            "trades; counted print is the winner book once. "
                            "Never double-count. 1h-bar MFE/MAE is a lower "
                            "bound on intrabar excursion."),
        "books": {},
    }

    for model in ("haircut", "taker"):
        per_slug, grand, trades = run_book(model)
        exc = mm.compute_excursions(trades, raw_by_coin)
        summary = mm.summarize(exc, cfg.UNDERLYINGS, cfg.COINS)
        out["books"][model] = {
            "per_slug": per_slug, "combined": grand,
            "excursion": summary,
        }
        for slug in UNDERLYINGS:
            print(_row(f"{model} {slug} COMBINED", per_slug[slug])
                  + f" sharpe={per_slug[slug]['sharpe']:.2f} "
                    f"maxDD={per_slug[slug]['max_dd_pct']:.1f}%")
        print(_row(f"{model} BOTH COMBINED", grand)
              + f" sharpe={grand['sharpe']:.2f} maxDD={grand['max_dd_pct']:.1f}%")
        for label in ("overall", "winners", "losers"):
            print(_exc_row(f"{model} EXC {label}", summary[label]))
        for slug in UNDERLYINGS:
            print(_exc_row(f"{model} EXC slug {slug}", summary["by_slug"][slug]))
        for coin in cfg.COINS:
            print(_exc_row(f"{model} EXC coin {coin}", summary["by_coin"][coin]))
        ov = summary["overall"]
        print(f"{model} capture excluded (MFE=0): "
              f"{ov['capture_excluded_mfe_zero']}/{ov['trades']}")
        if model == "haircut":
            gate = mm.evaluate_gate(
                summary, cfg.GATE_MIN_MEDIAN_CAPTURE,
                cfg.GATE_MIN_MEDIAN_WINNER_MAE_BP)
            out["gate"] = gate
            out["verdict"] = "PASS" if gate["passes"] else "FAIL"

    gate = out["gate"]
    print(f"GATE (haircut): median_capture={_fmt(gate['median_capture_ratio'], '.3f')} "
          f"(>=0.35: {gate['capture_condition']}) "
          f"median_winner_MAE={_fmt(gate['median_winner_mae_bp'], '.1f')}bp "
          f"(>-60: {gate['winner_mae_condition']}) verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
