"""Backtest runner for portfolio_overlay (batch 61).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to the fixed batch-61 window t in [1773525600000,
1796911200000) (2026-03-14 22:00 UTC -> 2026-12-10 14:00 UTC
exclusive), and runs the 6 books (day_of_week_effect + hammer x
BTC/ETH/HYPE, $10k each, own RiskConfigs, maker-haircut cost model
9bp RT, funding off).

Variants, all on daily book equity returns (overlay.py documents
the return-scaling approximation):
  (a) baseline     equal $10k/book; daily return = mean book return
  (b) inverse_vol  weekly weights prop. to 1/(30d coin vol)
  (c) throttle     halve exposure when prior-day DD > 10%,
                   restore when < 5%

Gate (fixed before running, CALIBRATION.md): a variant passes only
if maxDD improves >= 20% relative vs baseline with net retaining
>= 80%. ``baseline`` in results.json is the trade-frame aggregate
(batch 61's counted book); ``baseline_daily`` is the daily-compounded
equivalent used for the gate (includes MTM of positions open at
window end).

Usage (from repo root):
    python3 strategies/portfolio_overlay/run_portfolio_overlay.py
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
from strategies.portfolio_overlay import overlay, risk as po_risk

START_MS = 1773525600000
END_MS = 1796911200000
COINS = ["BTC", "ETH", "HYPE"]
SLUGS = ["day_of_week_effect", "hammer"]
START_CAPITAL = 60_000.0  # 6 books x $10k
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": (dowe_ind.add_indicators, dowe_sig.add_signals),
    "hammer": (hammer_ind.add_indicators, hammer_sig.add_signals),
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)].reset_index(drop=True)
    return df


def trade_aggregate(trades: pd.DataFrame) -> dict:
    """Counted-book aggregates from trade frames (exact key names)."""
    if trades is None or len(trades) == 0 or "net_pnl" not in trades.columns:
        return {"trades": 0, "wins": 0, "win_rate": 0.0, "net": 0.0,
                "gross": 0.0, "fees": 0.0, "PF": 0.0}
    net = trades["net_pnl"].to_numpy(dtype=float)
    wins = net > 0
    gross_win = float(net[wins].sum())
    gross_loss = float(-net[~wins].sum())
    return {
        "trades": int(len(net)),
        "wins": int(wins.sum()),
        "win_rate": float(wins.mean()),
        "net": float(net.sum()),
        "gross": float(trades["gross_pnl"].sum()),
        "fees": float(trades["fees_usd"].sum()),
        "PF": gross_win / gross_loss if gross_loss > 0 else (
            float("inf") if gross_win > 0 else 0.0),
    }


def _row(label, m):
    return (
        f"{label}: net=${m['net_pnl_usd']:.2f} sharpe={m['sharpe_daily']:.2f} "
        f"maxDD={m['max_dd_pct']:.2f}% worst_week={m['worst_week_pct']:.2f}% "
        f"(ending {m['worst_week_end']}) days={m['days']}"
    )


def main() -> None:
    books = []          # (slug, coin) in fixed order
    results = {}
    raw = {}
    bars = {}
    for coin in COINS:
        raw[coin] = load_coin(coin)
        bars[coin] = len(raw[coin])
    for slug, (add_ind, add_sig) in UNDERLYINGS.items():
        for coin in COINS:
            df = add_sig(add_ind(raw[coin]))
            res = run_backtest(df, po_risk.RISKS[slug], coin=coin,
                               interval="1h", warmup=po_risk.WARMUPS[slug],
                               use_funding=False)
            books.append((slug, coin))
            results[(slug, coin)] = (df, res)
    print(f"bars: {bars} window=[{START_MS}, {END_MS})")

    # ---- counted baseline: trade-frame aggregates ----
    all_trades = pd.concat(
        [results[b][1].trades for b in books if len(results[b][1].trades)],
        ignore_index=True)
    baseline = trade_aggregate(all_trades)
    per_strategy = {}
    per_book = {}
    for slug in SLUGS:
        tr = pd.concat(
            [results[(slug, c)][1].trades for c in COINS
             if len(results[(slug, c)][1].trades)], ignore_index=True)
        per_strategy[slug] = trade_aggregate(tr)
    for slug, coin in books:
        per_book[f"{slug}:{coin}"] = trade_aggregate(results[(slug, coin)][1].trades)
    print(f"BASELINE (trade frames, counted): trades={baseline['trades']} "
          f"wins={baseline['wins']} win%={100 * baseline['win_rate']:.1f} "
          f"net=${baseline['net']:.2f} gross=${baseline['gross']:.2f} "
          f"fees=${baseline['fees']:.2f} PF={baseline['PF']:.2f}")
    for slug in SLUGS:
        m = per_strategy[slug]
        print(f"  {slug}: trades={m['trades']} wins={m['wins']} "
              f"net=${m['net']:.2f} gross=${m['gross']:.2f} "
              f"fees=${m['fees']:.2f} PF={m['PF']:.2f}")

    # ---- daily book returns on a common day index ----
    book_daily_rets = {}
    for slug, coin in books:
        df, res = results[(slug, coin)]
        eq = overlay.daily_equity(df["t"].to_numpy(), res.equity.to_numpy())
        book_daily_rets[(slug, coin)] = overlay.daily_returns(eq)
    common_days = sorted(set.intersection(
        *[set(s.index) for s in book_daily_rets.values()]))
    book_rets = pd.DataFrame(
        {i: book_daily_rets[b].reindex(common_days)
         for i, b in enumerate(books)})
    book_coins = [coin for _, coin in books]

    # (a) baseline daily
    baseline_rets = book_rets.mean(axis=1)
    baseline_daily = overlay.portfolio_metrics(baseline_rets, START_CAPITAL)
    print(_row("BASELINE daily", baseline_daily))

    # correlation dow vs hammer daily portfolio returns
    dow_rets = book_rets[[i for i, b in enumerate(books)
                          if b[0] == "day_of_week_effect"]].mean(axis=1)
    hammer_rets = book_rets[[i for i, b in enumerate(books)
                             if b[0] == "hammer"]].mean(axis=1)
    corr = float(np.corrcoef(dow_rets.to_numpy(), hammer_rets.to_numpy())[0, 1])
    print(f"CORR dow vs hammer daily returns: {corr:.3f} "
          f"({len(common_days)} days)")

    # (b) inverse-vol
    coin_log_rets = {
        coin: overlay.daily_log_returns_from_closes(
            raw[coin]["t"].to_numpy(), raw[coin]["c"].to_numpy())
        for coin in COINS
    }
    weights = overlay.inverse_vol_weights(common_days, book_coins, coin_log_rets)
    invvol_rets = pd.Series(
        (weights.to_numpy() * book_rets.to_numpy()).sum(axis=1),
        index=common_days)
    invvol = overlay.portfolio_metrics(invvol_rets, START_CAPITAL)
    avg_weights = {f"{slug}:{coin}": float(weights[i].mean())
                   for i, (slug, coin) in enumerate(books)}
    print(_row("INVERSE_VOL daily", invvol))
    print(f"  avg weights: {avg_weights}")

    # (c) drawdown throttle on baseline daily returns
    exposure = overlay.throttle_exposure(baseline_rets)
    throttle_rets = baseline_rets * exposure
    throttle = overlay.portfolio_metrics(throttle_rets, START_CAPITAL)
    days_throttled = int((exposure < 1.0).sum())
    print(_row("THROTTLE daily", throttle))
    print(f"  days throttled: {days_throttled}/{len(common_days)}")

    gate = {
        "inverse_vol": overlay.evaluate_gate(baseline_daily, invvol),
        "throttle": overlay.evaluate_gate(baseline_daily, throttle),
    }
    gate["passes"] = bool(gate["inverse_vol"]["passes"]
                          or gate["throttle"]["passes"])
    print(f"GATE: {gate} verdict={'PASS' if gate['passes'] else 'FAIL'}")

    out = {
        "window": {"start_ms": START_MS, "end_ms": END_MS, "bars": bars},
        "cost_model": "maker-haircut 9bp RT (1.5bp fee + 3.0bp haircut per side)",
        "baseline": baseline,
        "per_strategy": per_strategy,
        "per_book": per_book,
        "baseline_daily": baseline_daily,
        "inverse_vol": {**invvol, "avg_weights": avg_weights},
        "throttle": {**throttle, "days_throttled": days_throttled},
        "correlation_dow_hammer_daily": corr,
        "daily_days": len(common_days),
        "first_return_day": overlay.day_label(common_days[0]),
        "last_return_day": overlay.day_label(common_days[-1]),
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }
    results_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results.json")
    with open(results_path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {results_path} ({os.path.getsize(results_path)} bytes)")


if __name__ == "__main__":
    main()
