"""Custom backtest runner for carry v2 (batch 57, ledger exp. #1).

Paper only. Does NOT use the directional harness
(strategies/backtest.py): the carry holds no directional position,
so it simulates hourly funding accrual directly on the local
funding cache (data/funding/{BTC,ETH,HYPE}_1h.csv) plus the local
candle cache (data/candles/{BTC,ETH,HYPE}_1h.csv, used only for
the hourly bar grid).

Window (fixed, re-derived): t in [1791381600000, 1796565600000) =
2026-10-07 14:00 UTC -> 2026-12-06 14:00 UTC (60 days, 1,440 bars).

Simulation convention (causal, no lookahead):
  * Each bar, funding accrues FIRST to the coin held entering the
    bar: funding PnL += $10,000 x funding_rate of the held coin.
    Sign: funding_rate > 0 means longs pay shorts, so the SHORT
    perp EARNS +rate (verified against strategies/funding_fade
    and strategies/backtest.py funding_pnl_usd).
  * The carry decision for bar i (open/close/switch, from the
    trailing-24h gate and 7d averages through bar i) is applied at
    the END of bar i, so it takes effect for hour i+1.
  * Costs (blended maker/IOC-fallback, execution.py): open from
    flat / close to flat = 2 legs x $10,000 x 0.00027 = $5.40;
    switch = 4 legs = $10.80. Any carry still open at the last
    bar is closed at $5.40.
  * Notional is fixed at $10,000 (no compounding); APR is
    net / $10,000 annualised over the window hours.

PREDICTED-FUNDING CAVEAT: the backtest validates persistence +
rotation + maker costs WITHOUT the predicted-funding agreement
leg — no historical predicted-funding series exists. The live
paper leg (gate.check_predicted_agreement) can only make entries
stricter, so the backtest APR is an upper bound on that axis
too. Spot-leg borrow/custody costs and basis risk are likewise
NOT modelled: the result is an upper bound, as batch 55 did.

GATE (ledger exp. #1): net APR > 4.5% after all modelled costs.

Usage (from repo root):
    python3 strategies/carry_v2/run_backtest.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.carry_v2 import backtest, execution, gate
from strategies.carry_v2.gate import COINS

START_MS = 1791381600000
END_MS = 1796565600000
GATE_APR_PCT = 4.5
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "candles")


def load_grid() -> pd.DataFrame:
    """Hourly bar grid: union of candle timestamps in the window."""
    ts = set()
    for coin in COINS:
        path = os.path.join(DATA_DIR, f"{coin}_1h.csv")
        df = pd.read_csv(path, usecols=["t"])
        df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)]
        ts.update(df["t"].astype("int64").tolist())
    grid = pd.DataFrame({"t": sorted(ts)}).reset_index(drop=True)
    return grid


def main() -> None:
    grid = load_grid()
    df = backtest.add_signals(gate.add_indicators(grid))
    res = backtest.simulate(df)

    print(f"Window: t in [{START_MS}, {END_MS}) "
          f"(2026-10-07 14:00 UTC -> 2026-12-06 14:00 UTC)")
    print(f"Bars in window: {res['bars']}")
    print()
    print(f"Notional: ${execution.NOTIONAL:,.0f} | Gate: trailing-24h mean "
          f"funding > {gate.GATE_RATE * 100:.4f}%/hr | Min hold: "
          f"{execution.MIN_HOLD_HOURS}h")
    print(f"Blended leg cost: {execution.BLENDED_LEG_COST:.5f} "
          f"(maker {execution.MAKER_LEG_COST:.5f} x "
          f"{1 - execution.IOC_FALLBACK_FRAC:.0%} + taker "
          f"{execution.TAKER_LEG_COST:.5f} x "
          f"{execution.IOC_FALLBACK_FRAC:.0%})")
    print(f"Switch cost: ${execution.SWITCH_COST_USD:.2f} (4 legs) | "
          f"Open/close cost: ${execution.OPEN_CLOSE_COST_USD:.2f} (2 legs)")
    print(f"Rotation rule: (candidate 7d avg - held 7d avg) x "
          f"{execution.HORIZON_HOURS}h x ${execution.NOTIONAL:,.0f} > "
          f"${execution.ROTATION_GAIN_THRESHOLD_USD:.2f} "
          f"(> {execution.ROTATION_GAP_RATE * 100:.4f}%/hr gap)")
    print()
    print("| Metric | Value |")
    print("|---|---|")
    print(f"| Funding earned (gross) | ${res['funding_earned_usd']:.2f} |")
    print(f"| Fees (open/close + switches) | ${res['fees_usd']:.2f} |")
    print(f"| Net $ | ${res['net_usd']:.2f} |")
    print(f"| APR on ${execution.NOTIONAL:,.0f} | {res['apr_pct']:.2f}% |")
    print(f"| Switches | {res['switches']} |")
    print(f"| Opens / closes | {res['opens']} / {res['closes']} |")
    print(f"| Hours invested | {res['invested_hours']} / {res['bars']} "
          f"({res['invested_pct']:.1f}%) |")
    print()
    print("| Coin | Hours held | Funding $ | Switches to | Opens |")
    print("|---|---|---|---|---|")
    for c in COINS:
        pc = res["per_coin"][c]
        print(f"| {c} | {pc['hours']} | {pc['funding_usd']:.2f} | "
              f"{pc['switches_to']} | {pc['opens']} |")
    print()
    print("Gate / 7d-average funding series stats (over window bars, %/hr):")
    print("| Coin | Mean 7d avg | Min 7d avg | Max 7d avg | "
          "Hours gated | Hours 7d avg < 0 | Mean hourly rate |")
    print("|---|---|---|---|---|---|---|")
    for c in COINS:
        s = df[f"fund_7d_{c}"]
        gated = int(df[f"gate_{c}"].sum())
        neg = int((s < 0).sum())
        print(f"| {c} | {100 * s.mean():.4f}% | {100 * s.min():.4f}% | "
              f"{100 * s.max():.4f}% | {gated} "
              f"({100 * gated / len(df):.1f}%) | {neg} | "
              f"{100 * df[f'fund_{c}'].mean():.4f}% |")
    print()
    print("Open/close/switch events:")
    for t, frm, to, kind in res["events"]:
        ts = pd.to_datetime(t, unit="ms", utc=True).strftime("%Y-%m-%d %H:%M UTC")
        print(f"  {ts} {kind}: {frm} -> {to}")
    print()
    verdict = "PASS" if res["apr_pct"] > GATE_APR_PCT else "FAIL"
    print(f"GATE: net APR {res['apr_pct']:.2f}% vs {GATE_APR_PCT:.1f}% "
          f"threshold -> {verdict}")


if __name__ == "__main__":
    main()
