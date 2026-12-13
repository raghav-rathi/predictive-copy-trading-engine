"""Runner for winner_streak_runs (batch 64).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797170400000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), pools every closed trade, orders them by exit time,
and tests serial independence: Wald-Wolfowitz runs test on win/loss
signs, lag-1 autocorrelation of net PnL, longest streaks vs a seeded
permutation null (2000 draws), PnL after a win vs after a loss.
One trade set ordered once — never double-counted.

Gate (CALIBRATION.md, pre-registered, haircut primary): PASS only
if runs-test |z| < 1.96 AND |lag-1 autocorrelation| < 0.15.

Usage (from repo root):
    python3 strategies/winner_streak_runs/run_winner_streak_runs.py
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
from strategies.winner_placebo.placebo import combine_results
from strategies.winner_streak_runs import risk as cfg
from strategies.winner_streak_runs import streak_runs as sr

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


def _stats(label: str, a: dict) -> None:
    r, s, c = a["runs_test"], a["streaks"], a["conditional"]
    print(f"{label}: n={a['n_trades']} wins={r['n_wins']} losses={r['n_losses']} "
          f"runs={r['runs']} expected={r['expected_runs']:.1f} "
          f"z={r['z']:.3f} p={r['p_two_sided']:.4f} "
          f"lag1={a['lag1_autocorr']:.4f}")
    print(f"{label}: longest_win={s['longest_win_streak']} "
          f"(perm mean {s['perm_mean_longest_win']:.2f}, p95 "
          f"{s['perm_p95_longest_win']:.0f}, P>={s['p_win_streak_ge_observed']:.3f}) "
          f"longest_loss={s['longest_loss_streak']} "
          f"(perm mean {s['perm_mean_longest_loss']:.2f}, p95 "
          f"{s['perm_p95_longest_loss']:.0f}, P>={s['p_loss_streak_ge_observed']:.3f})")
    print(f"{label}: after_win n={c['after_win_trades']} "
          f"mean=${c['after_win_mean_net_usd']:.2f} "
          f"win%={100 * c['after_win_win_rate']:.1f} | "
          f"after_loss n={c['after_loss_trades']} "
          f"mean=${c['after_loss_mean_net_usd']:.2f} "
          f"win%={100 * c['after_loss_win_rate']:.1f}")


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
        "method": {
            "ordering": "exit_t, tie-break entry_t/underlying/coin",
            "sign": "win if net_pnl > 0 else loss",
            "runs_test": "Wald-Wolfowitz, normal approx, no continuity corr",
            "permutations": cfg.N_PERMUTATIONS,
            "permutation_seed": cfg.PERMUTATION_SEED,
        },
        "diagnostic_note": ("One pooled trade set ordered once by exit "
                            "time; sub-books overlap in time. Never "
                            "double-count."),
        "books": {},
    }

    for model in ("haircut", "taker"):
        per_slug, grand, trades = run_book(model)
        ordered = sr.order_trades(trades)
        analysis = sr.analyze(ordered["net_pnl"].to_numpy(float),
                              n_permutations=cfg.N_PERMUTATIONS,
                              seed=cfg.PERMUTATION_SEED)
        by_slug = {}
        for slug in UNDERLYINGS:
            sub = sr.order_trades(trades[trades["underlying"] == slug])
            by_slug[slug] = sr.analyze(sub["net_pnl"].to_numpy(float),
                                       n_permutations=cfg.N_PERMUTATIONS,
                                       seed=cfg.PERMUTATION_SEED)
        out["books"][model] = {
            "per_slug": per_slug, "combined": grand,
            "pooled_analysis": analysis, "by_underlying": by_slug,
        }
        for slug in UNDERLYINGS:
            print(_row(f"{model} {slug} COMBINED", per_slug[slug])
                  + f" sharpe={per_slug[slug]['sharpe']:.2f} "
                    f"maxDD={per_slug[slug]['max_dd_pct']:.1f}%")
        print(_row(f"{model} BOTH COMBINED", grand)
              + f" sharpe={grand['sharpe']:.2f} maxDD={grand['max_dd_pct']:.1f}%")
        _stats(f"{model} POOLED", analysis)
        for slug in UNDERLYINGS:
            _stats(f"{model} {slug}", by_slug[slug])
        if model == "haircut":
            gate = sr.evaluate_gate(analysis)
            out["gate"] = gate
            out["verdict"] = "PASS" if gate["passes"] else "FAIL"

    gate = out["gate"]
    print(f"GATE (haircut): |z|={abs(gate['runs_z']):.3f} "
          f"(<1.96: {gate['runs_ok']}) "
          f"|lag1|={abs(gate['lag1_autocorr']):.4f} "
          f"(<0.15: {gate['lag1_ok']}) verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
