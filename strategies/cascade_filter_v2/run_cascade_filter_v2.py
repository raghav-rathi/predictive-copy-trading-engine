"""Backtest runner for cascade_filter_v2.

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative
paths), drops duplicate timestamps, filters to the fixed batch-60
window t in [1773525600000, 1796824800000) (2026-03-14 22:00 UTC ->
2026-12-09 14:00 UTC exclusive, last bar 2026-12-09 13:00 UTC),
then runs strategies.backtest.run_backtest per coin with
use_funding=False and $10k start equity per coin.

For each registry winner (day_of_week_effect, hammer) it runs three
entry-filter variants — "none" (no filter), "blanket6" (batch-57
6-bar blanket stand-aside), "dir3" (refined: 3 bars, only when the
cascade is against the entry) — each under the underlying's OWN
RiskConfig with the maker-with-adverse-selection-haircut cost model
(9bp round trip: 0.015% maker fee + 0.03% haircut per side), and
again under the taker model (11bp round trip) as a sensitivity.
The only difference between variants in a pair is the entry veto.

Also runs the markout analysis (markouts.py): the 6-bar post-entry
markout of every raw entry signal, split post-cascade vs not and
toxic vs momentum-aligned — the adverse-selection measurement.

Gate (fixed before running, see CALIBRATION.md): the refined dir3
rule beats BOTH blanket6 and none on combined net (dowe + hammer)
under the haircut model.

Usage (from repo root):
    python3 strategies/cascade_filter_v2/run_cascade_filter_v2.py
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.cascade_filter_v2 import indicators as filt_ind
from strategies.cascade_filter_v2 import markouts as mk
from strategies.cascade_filter_v2 import risk as filt_risk
from strategies.cascade_filter_v2 import signals as filt_sig
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import risk as dowe_risk
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import risk as hammer_risk
from strategies.hammer import signals as hammer_sig

START_MS = 1773525600000
END_MS = 1796824800000
COINS = ["BTC", "ETH", "HYPE"]
VARIANTS = ("none", "blanket6", "dir3")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators,
        "signals": dowe_sig.add_signals,
        "risk_haircut": filt_risk.RISK_DOWE_HAIRCUT,
        "risk_taker": filt_risk.RISK_DOWE_TAKER,
        "warmup": dowe_risk.WARMUP,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators,
        "signals": hammer_sig.add_signals,
        "risk_haircut": filt_risk.RISK_HAMMER_HAIRCUT,
        "risk_taker": filt_risk.RISK_HAMMER_TAKER,
        "warmup": hammer_risk.WARMUP,
    },
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)].reset_index(drop=True)
    return df


def _sharpe_maxdd(equity: pd.Series, bars_per_year: int = 8760):
    rets = equity.pct_change().fillna(0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(bars_per_year)) if rets.std() > 0 else 0.0
    dd = (equity - equity.cummax()) / equity.cummax()
    return sharpe, float(dd.min() * 100)


def _combined(results: dict) -> dict:
    """Combine per-coin BacktestResults into one $30k-curve summary."""
    curves = []
    trades_list = []
    for coin in COINS:
        eq = results[coin].equity.copy()
        eq.index = load_coin(coin)["t"].to_numpy()
        curves.append(eq)
        trades_list.append(results[coin].trades)
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(10_000.0)
    sharpe, maxdd = _sharpe_maxdd(summed)
    trades = pd.concat(trades_list, ignore_index=True)
    if "net_pnl" not in trades.columns:  # zero trades on every coin
        trades = pd.DataFrame(
            {
                "net_pnl": pd.Series(dtype=float),
                "gross_pnl": pd.Series(dtype=float),
                "fees_usd": pd.Series(dtype=float),
            }
        )
    wins = trades[trades["net_pnl"] > 0]
    gross_win = wins["net_pnl"].sum()
    gross_loss = -trades[trades["net_pnl"] <= 0]["net_pnl"].sum()
    n = len(trades)
    return {
        "trades": n,
        "win_rate": float(len(wins) / n) if n else 0.0,
        "net_pnl_usd": float(trades["net_pnl"].sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "sharpe": sharpe,
        "max_dd_pct": maxdd,
        "expectancy_usd": float(trades["net_pnl"].mean()) if n else 0.0,
        "profit_factor": float(gross_win / gross_loss) if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0),
        "end_equity": float(summed.iloc[-1]),
    }


def _row(label: str, m: dict) -> str:
    return (
        f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
        f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
        f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
        f"sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}% "
        f"expectancy=${m['expectancy_usd']:.2f}"
    )


def main() -> None:
    out = {
        "window": {"start_ms": START_MS, "end_ms": END_MS},
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% adverse-selection haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "markouts": {},
        "results": {},
    }

    # ---- (a) markout / adverse-selection measurement (variant-free) ----
    for slug, cfg in UNDERLYINGS.items():
        all_rows = []
        for coin in COINS:
            df = load_coin(coin)
            df = cfg["indicators"](df)
            df = cfg["signals"](df)
            df = filt_ind.add_indicators(df)
            rows = mk.entry_markouts(df)
            rows["coin"] = coin
            all_rows.append(rows)
            s = mk.summarise(rows)
            out["markouts"].setdefault(slug, {})[coin] = s
            print(
                f"MARKOUT {slug} {coin}: signals={s['n_signals']} "
                f"post_cascade={s['n_post_cascade']} "
                f"mean_all={s['mean_markout_bp_all']:.1f}bp "
                f"mean_post_cascade={s['mean_markout_bp_post_cascade']:.1f}bp "
                f"mean_not_post={s['mean_markout_bp_not_post_cascade']:.1f}bp "
                f"toxic={s['n_toxic']} mean_toxic={s['mean_markout_bp_toxic']:.1f}bp "
                f"aligned={s['n_aligned']} mean_aligned={s['mean_markout_bp_aligned']:.1f}bp"
            )
        combined_rows = pd.concat(all_rows, ignore_index=True)
        s = mk.summarise(combined_rows)
        out["markouts"][slug]["combined"] = s
        print(
            f"MARKOUT {slug} COMBINED: signals={s['n_signals']} "
            f"post_cascade={s['n_post_cascade']} "
            f"mean_all={s['mean_markout_bp_all']:.1f}bp "
            f"mean_post_cascade={s['mean_markout_bp_post_cascade']:.1f}bp "
            f"mean_not_post={s['mean_markout_bp_not_post_cascade']:.1f}bp "
            f"toxic={s['n_toxic']} mean_toxic={s['mean_markout_bp_toxic']:.1f}bp "
            f"aligned={s['n_aligned']} mean_aligned={s['mean_markout_bp_aligned']:.1f}bp"
        )

    # ---- (b) variant backtests under both cost models ----
    for model in ("haircut", "taker"):
        for slug, cfg in UNDERLYINGS.items():
            for variant in VARIANTS:
                results = {}
                for coin in COINS:
                    df = load_coin(coin)
                    df = cfg["indicators"](df)
                    df = cfg["signals"](df)
                    df = filt_ind.add_indicators(df)
                    df = filt_sig.apply_overlay(df, variant=variant)
                    risk = cfg["risk_haircut"] if model == "haircut" else cfg["risk_taker"]
                    res = run_backtest(df, risk, coin=coin, interval="1h",
                                       warmup=cfg["warmup"], use_funding=False)
                    results[coin] = res
                    m = res.metrics()
                    gross = float(res.trades["gross_pnl"].sum()) if len(res.trades) else 0.0
                    coin_out = {
                        "bars": len(df),
                        "trades": int(m["trades"]),
                        "win_rate": m["win_rate"],
                        "net_pnl_usd": m["net_pnl_usd"],
                        "gross_pnl_usd": gross,
                        "total_fees_usd": m["total_fees_usd"],
                        "sharpe": m["sharpe"],
                        "max_dd_pct": m["max_dd_pct"],
                        "expectancy_usd": m["expectancy_usd"],
                        "profit_factor": m["profit_factor"],
                    }
                    out["results"].setdefault(model, {}).setdefault(slug, {}).setdefault(variant, {})[coin] = coin_out
                    print(f"{model} {slug} {variant} {coin}: " + _row("", coin_out).lstrip(": "))
                combined = _combined(results)
                out["results"][model][slug][variant]["combined"] = combined
                print(_row(f"{model} {slug} {variant} COMBINED", combined))

    # ---- gate: dir3 beats blanket6 AND none on combined net (haircut) ----
    gate = {}
    for slug in UNDERLYINGS:
        h = out["results"]["haircut"][slug]
        d_dir3_blanket = h["dir3"]["combined"]["net_pnl_usd"] - h["blanket6"]["combined"]["net_pnl_usd"]
        d_dir3_none = h["dir3"]["combined"]["net_pnl_usd"] - h["none"]["combined"]["net_pnl_usd"]
        gate[slug] = {
            "dir3_minus_blanket6_usd": d_dir3_blanket,
            "dir3_minus_none_usd": d_dir3_none,
            "passes": bool(d_dir3_blanket > 0 and d_dir3_none > 0),
        }
        print(
            f"GATE {slug}: dir3-blanket6=${d_dir3_blanket:.2f} "
            f"dir3-none=${d_dir3_none:.2f} passes={gate[slug]['passes']}"
        )
    comb = {v: sum(out["results"]["haircut"][s][v]["combined"]["net_pnl_usd"] for s in UNDERLYINGS) for v in VARIANTS}
    comb_pass = bool(comb["dir3"] > comb["blanket6"] and comb["dir3"] > comb["none"])
    gate["combined"] = {
        "net_none_usd": comb["none"],
        "net_blanket6_usd": comb["blanket6"],
        "net_dir3_usd": comb["dir3"],
        "dir3_minus_blanket6_usd": comb["dir3"] - comb["blanket6"],
        "dir3_minus_none_usd": comb["dir3"] - comb["none"],
        "passes": comb_pass,
    }
    print(
        f"GATE COMBINED (haircut): none=${comb['none']:.2f} "
        f"blanket6=${comb['blanket6']:.2f} dir3=${comb['dir3']:.2f} "
        f"passes={comb_pass}"
    )
    out["gate"] = gate
    out["verdict"] = "PASS" if comb_pass else "FAIL"

    results_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(results_path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {results_path}")
    print("JSON:" + json.dumps(out, default=str))


if __name__ == "__main__":
    main()
