"""Backtest runner for cascade_standaside on the local candle cache.

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv, drops duplicate
timestamps (keep first), filters to the fixed batch-57 window
t in [1773525600000, 1796565600000) (2026-03-14 22:00 UTC ->
2026-12-06 14:00 UTC exclusive, last bar 2026-12-06 13:00 UTC),
then runs strategies.backtest.run_backtest per coin with
use_funding=False and $10k start equity.

For each of the ledger's two registry winners (day_of_week_effect,
hammer) it runs the underlying WITH and WITHOUT the stand-aside
overlay — 4 runs per coin set, combined across coins — each under
the underlying's OWN RiskConfig, so the only difference between a
pair is the entry veto. Also prints cascade-hour counts per coin
and the post-cascade 6-bar continuation check (fraction of cascade
bars where the close 6 bars later is further in the cascade
direction).

Usage (from repo root):
    python3 strategies/cascade_standaside/run_backtest.py
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.cascade_standaside import indicators as casc_ind
from strategies.cascade_standaside import signals as casc_sig
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import risk as dowe_risk
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import risk as hammer_risk
from strategies.hammer import signals as hammer_sig

START_MS = 1773525600000
END_MS = 1796565600000
COINS = ["BTC", "ETH", "HYPE"]

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators,
        "signals": dowe_sig.add_signals,
        "risk": dowe_risk.RISK,
        "warmup": dowe_risk.WARMUP,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators,
        "signals": hammer_sig.add_signals,
        "risk": hammer_risk.RISK,
        "warmup": hammer_risk.WARMUP,
    },
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join("data", "candles", f"{coin}_1h.csv")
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
    out = {"window": {"start_ms": START_MS, "end_ms": END_MS}, "cascade": {}, "continuation": {}, "results": {}}

    for slug, cfg in UNDERLYINGS.items():
        for variant in ("without", "with"):
            results = {}
            for coin in COINS:
                df = load_coin(coin)
                df = cfg["indicators"](df)
                df = cfg["signals"](df)
                if variant == "with":
                    df = casc_ind.add_indicators(df)
                    df = casc_sig.apply_overlay(df)
                res = run_backtest(df, cfg["risk"], coin=coin, interval="1h",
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
                out["results"].setdefault(slug, {}).setdefault(variant, {})[coin] = coin_out
                print(f"{slug} {variant} {coin}: " + _row("", coin_out).lstrip(": "))

            combined = _combined(results)
            out["results"][slug][variant]["combined"] = combined
            print(_row(f"{slug} {variant} COMBINED", combined))

    # Cascade counts + continuation check (underlying-independent).
    tot_casc = tot_scored = tot_cont = 0
    for coin in COINS:
        df = casc_ind.add_indicators(load_coin(coin))
        counts = casc_ind.cascade_counts(df)
        cont = casc_ind.continuation_rate(df)
        out["cascade"][coin] = counts
        out["continuation"][coin] = cont
        tot_casc += counts["n_cascade"]
        tot_scored += cont["n_scored"]
        tot_cont += cont["n_continued"]
        print(
            f"CASCADE {coin}: bars={counts['bars']} cascades={counts['n_cascade']} "
            f"(up={counts['n_up']} down={counts['n_down']}) "
            f"stand_aside_bars={counts['n_stand_aside_bars']} "
            f"({100 * counts['n_stand_aside_bars'] / counts['bars']:.1f}% of bars) "
            f"continuation {cont['n_continued']}/{cont['n_scored']} "
            f"= {100 * cont['rate']:.1f}%"
        )
    overall_rate = tot_cont / tot_scored if tot_scored else float("nan")
    out["continuation"]["combined"] = {
        "n_cascade": tot_casc,
        "n_scored": tot_scored,
        "n_continued": tot_cont,
        "rate": overall_rate,
    }
    print(
        f"CONTINUATION COMBINED: {tot_cont}/{tot_scored} "
        f"= {100 * overall_rate:.1f}% (ledger review claim ~44%)"
    )

    # Verdict: helps / hurts / neutral per strategy and combined.
    # Neutral if the overlay changes combined net by < $100.
    for slug in UNDERLYINGS:
        wo = out["results"][slug]["without"]["combined"]
        w = out["results"][slug]["with"]["combined"]
        delta = w["net_pnl_usd"] - wo["net_pnl_usd"]
        verdict = "neutral" if abs(delta) < 100 else ("helps" if delta > 0 else "hurts")
        out["results"][slug]["verdict"] = verdict
        out["results"][slug]["delta_net_usd"] = delta
        print(
            f"VERDICT {slug}: {verdict} "
            f"(with ${w['net_pnl_usd']:.2f} vs without ${wo['net_pnl_usd']:.2f}, "
            f"delta ${delta:.2f}, trades {wo['trades']} -> {w['trades']})"
        )
    comb_delta = sum(out["results"][s]["delta_net_usd"] for s in UNDERLYINGS)
    comb_verdict = "neutral" if abs(comb_delta) < 100 else ("helps" if comb_delta > 0 else "hurts")
    out["verdict_combined"] = comb_verdict
    out["delta_net_usd_combined"] = comb_delta
    print(f"VERDICT COMBINED: {comb_verdict} (delta ${comb_delta:.2f})")

    print("JSON:" + json.dumps(out))


if __name__ == "__main__":
    main()
