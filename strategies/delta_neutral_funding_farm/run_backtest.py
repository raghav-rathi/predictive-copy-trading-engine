"""Custom backtest runner for the delta-neutral funding farm.

Paper only. Does NOT use the directional harness
(strategies/backtest.py): the farm holds no directional position,
so it simulates hourly funding accrual directly on the local
funding cache (data/funding/{BTC,ETH,HYPE}_1h.csv) plus the local
candle cache (data/candles/{BTC,ETH,HYPE}_1h.csv, used only for
the hourly bar grid).

Window (fixed, re-derived): t in [1773525600000, 1796392800000) =
2026-03-14 22:00 UTC -> 2026-12-04 14:00 UTC.

Simulation convention (causal, no lookahead):
  * Each bar, funding accrues FIRST to the coin held entering the
    bar: funding PnL += $10,000 x funding_rate of the held coin.
    Sign: funding_rate > 0 means longs pay shorts, so the SHORT
    perp EARNS +rate (verified against strategies/funding_fade
    and strategies/backtest.py funding_pnl_usd).
  * The farm decision for bar i (open/close/switch, from the 7d
    averages through bar i) is applied at the END of bar i, so it
    takes effect for hour i+1.
  * Costs: open from flat / close to flat = 2 legs x $10,000 x
    (0.00045 + 0.0001) = $11.00; switch = 4 legs = $22.00. Any
    farm still open at the last bar is closed at $11.00.
  * Notional is fixed at $10,000 (no compounding); APY is
    net / $10,000 annualised over the window hours.

Usage (from repo root):
    python3 strategies/delta_neutral_funding_farm/run_backtest.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.delta_neutral_funding_farm import indicators, risk, signals
from strategies.delta_neutral_funding_farm.indicators import COINS

START_MS = 1773525600000
END_MS = 1796392800000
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


def simulate(df: pd.DataFrame) -> dict:
    """Run the funding-accrual simulation over a signal frame.

    ``df`` must carry fund_<COIN>, fund_7d_<COIN>, fund_7d_top,
    funding_rank (from indicators.add_indicators) and farm_coin /
    farm_action (from signals.add_signals). Returns a results dict.
    """
    n = len(df)
    fund = {c: df[f"fund_{c}"].to_numpy(dtype=float) for c in COINS}
    coin_held = df["farm_coin"].to_numpy()
    action = df["farm_action"].to_numpy()

    held = None
    funding_earned = 0.0
    fees = 0.0
    invested_hours = 0
    switches = 0
    opens = 0
    closes = 0
    events = []
    per_coin = {
        c: {"hours": 0, "funding_usd": 0.0, "switches_to": 0, "opens": 0}
        for c in COINS
    }

    for i in range(n):
        # 1) funding accrues to the coin held entering this bar.
        if held is not None:
            earn = risk.NOTIONAL * fund[held][i]
            funding_earned += earn
            per_coin[held]["funding_usd"] += earn
            per_coin[held]["hours"] += 1
            invested_hours += 1
        # 2) apply this bar's farm decision (effective hour i+1).
        act = action[i]
        if act == "open":
            fees += risk.OPEN_CLOSE_COST_USD
            opens += 1
            held = str(coin_held[i])
            per_coin[held]["opens"] += 1
            events.append((int(df["t"].iloc[i]), None, held, "open"))
        elif act == "close":
            fees += risk.OPEN_CLOSE_COST_USD
            closes += 1
            events.append((int(df["t"].iloc[i]), held, None, "close"))
            held = None
        elif act == "switch":
            fees += risk.SWITCH_COST_USD
            switches += 1
            new = str(coin_held[i])
            per_coin[new]["switches_to"] += 1
            events.append((int(df["t"].iloc[i]), held, new, "switch"))
            held = new

    # Close any farm still open at the end of the window.
    if held is not None:
        fees += risk.OPEN_CLOSE_COST_USD
        closes += 1
        events.append((int(df["t"].iloc[n - 1]), held, None, "close@window-end"))
        held = None

    net = funding_earned - fees
    apy = net / risk.NOTIONAL * 8760.0 / n * 100.0 if n else 0.0
    return {
        "bars": n,
        "funding_earned_usd": funding_earned,
        "fees_usd": fees,
        "net_usd": net,
        "apy_pct": apy,
        "switches": switches,
        "opens": opens,
        "closes": closes,
        "invested_hours": invested_hours,
        "invested_pct": 100.0 * invested_hours / n if n else 0.0,
        "per_coin": per_coin,
        "events": events,
    }


def main() -> None:
    grid = load_grid()
    df = signals.add_signals(indicators.add_indicators(grid))
    res = simulate(df)

    print(f"Window: t in [{START_MS}, {END_MS}) "
          f"(2026-03-14 22:00 UTC -> 2026-12-04 14:00 UTC)")
    print(f"Bars in window: {res['bars']}")
    print()
    print(f"Notional: ${risk.NOTIONAL:,.0f} | Switch cost: "
          f"${risk.SWITCH_COST_USD:.2f} (4 legs) | Open/close cost: "
          f"${risk.OPEN_CLOSE_COST_USD:.2f} (2 legs)")
    print(f"Switch rule: (candidate 7d avg - held 7d avg) x "
          f"{risk.HORIZON_HOURS}h x ${risk.NOTIONAL:,.0f} > "
          f"${risk.SWITCH_COST_USD:.2f} "
          f"(> {risk.SWITCH_THRESHOLD_APY_PTS:.2f} APY points)")
    print()
    print("| Metric | Value |")
    print("|---|---|")
    print(f"| Funding earned (gross) | ${res['funding_earned_usd']:.2f} |")
    print(f"| Fees (open/close + switches) | ${res['fees_usd']:.2f} |")
    print(f"| Net $ | ${res['net_usd']:.2f} |")
    print(f"| APY on ${risk.NOTIONAL:,.0f} | {res['apy_pct']:.2f}% |")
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
    print("7d-average funding series stats (over window bars, %/hr):")
    print("| Coin | Mean 7d avg | Min 7d avg | Max 7d avg | "
          "Hours ranked top | Hours 7d avg < 0 | Mean hourly rate |")
    print("|---|---|---|---|---|---|---|")
    for c in COINS:
        s = df[f"fund_7d_{c}"]
        top_share = int((df["funding_rank"] == c).sum())
        neg = int((s < 0).sum())
        print(f"| {c} | {100 * s.mean():.4f}% | {100 * s.min():.4f}% | "
              f"{100 * s.max():.4f}% | {top_share} "
              f"({100 * top_share / len(df):.1f}%) | {neg} | "
              f"{100 * df[f'fund_{c}'].mean():.4f}% |")
    print()
    print("Switch/close events (first 20):")
    for t, frm, to, kind in res["events"][:20]:
        ts = pd.to_datetime(t, unit="ms", utc=True).strftime("%Y-%m-%d %H:%M UTC")
        print(f"  {ts} {kind}: {frm} -> {to}")
    if len(res["events"]) > 20:
        print(f"  ... ({len(res['events']) - 20} more events)")


if __name__ == "__main__":
    main()
