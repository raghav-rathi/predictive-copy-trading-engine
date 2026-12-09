"""Custom backtest runner for carry v4 (batch 60, ledger exp. #1).

Paper only. Regime-triggered, per-coin funding carry (BTC/ETH/
HYPE/SOL, $10,000 fixed notional per deployed coin, no
compounding), with HONEST spot-leg costs (spot maker 4.0bp + perp
maker 1.5bp per leg change = 5.5bp; 11bp maker-only round trip).

Main window (fixed, re-derived from today's date): t in
[1789048800000, 1796824800000) = 2026-09-10 14:00 UTC ->
2026-12-09 14:00 UTC (90 days, 2,160 bars). Funding frames are
loaded with 720h of warmup before the window start so the
trailing-30d trigger is defined from the first backtest bar.
SOL funding is fetched live on first run (fundingHistory, 10-day
chunks) and cached to strategies/carry_v4/sol_funding_1h.csv.

Falsification check: the SAME trigger is evaluated over the v3
window (2026-10-09 14:00 -> 2026-12-08 14:00 UTC) — a window
where v3's strict 24h-mean gate DID deploy (HYPE, 338h, 2.30%
APR). If the 30d-mean trigger deploys nothing there either, the
trigger is stricter than the regime that produced v3's (already
failing) 2.30% — i.e. it only fires in mania regimes absent from
both windows, and the FAIL is a regime shortfall, not a gate
tuning problem.

Simulation convention (causal, no lookahead): funding accrues
FIRST to the direction held entering each bar; the daily trigger
decision (00:00 UTC bar) applies at the END of that bar,
effective the next hour. Costs: open/close $5.50, switch $11.00
(honest maker model); the spot-free sensitivity re-prices the
SAME realised events at $1.50 / $3.00 (perp-maker only — the
v2/v3 upper-bound axis).

GATE (ledger exp. #1): any coin clears 4.5% net APR after ALL
modelled costs, standard direction only (reverse deployments are
an upper bound — spot borrow unmodelled — and never gate-eligible).

Usage (from repo root):
    python3 -m strategies.carry_v4.run_backtest
"""

import datetime
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.carry_v4 import backtest, execution, funding, trigger
from strategies.carry_v4.funding import COINS

START_MS = 1789048800000  # 2026-09-10 14:00 UTC
END_MS = 1796824800000    # 2026-12-09 14:00 UTC (exclusive)
FALS_START_MS = 1791554400000  # 2026-10-09 14:00 UTC (v3 window)
FALS_END_MS = 1796738400000    # 2026-12-08 14:00 UTC
GATE_APR_PCT = 4.5
WARMUP_MS = trigger.WINDOW_HOURS * 3600 * 1000
PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RESULTS = os.path.join(PACKAGE_DIR, "results.json")


def utc(ms):
    return datetime.datetime.fromtimestamp(
        ms / 1000, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")


def load_funding_frames():
    """Full funding frames (with warmup) for all four coins."""
    frames = {}
    for coin in COINS:
        if coin == "SOL":
            frames[coin] = funding.load_sol_funding()
        else:
            frames[coin] = funding.load_local_funding(coin)
    return frames


def run_window(frames, start_ms, end_ms, label):
    """Trigger evaluation + simulation over one window.

    Returns (result_dict, frame_with_signals). The frame is built
    with warmup before ``start_ms`` (trigger stats need 720h of
    history) and clipped to the window before the state machine.
    """
    warm_start = start_ms - WARMUP_MS
    sub = {}
    for coin in COINS:
        f = frames[coin]
        f = f[(f["t"] >= warm_start) & (f["t"] < end_ms)]
        sub[coin] = f
    # Trigger columns need the warmup rows: build on the full
    # (warmup + window) frame, then clip to the window.
    full = pd.DataFrame({"t": sorted(set().union(
        *[set(sub[c]["t"]) for c in COINS]))})
    full = full[(full["t"] >= warm_start) & (full["t"] < end_ms)]
    full = full.reset_index(drop=True)
    for coin in COINS:
        full = full.merge(
            sub[coin][["t", "funding_rate"]].rename(
                columns={"funding_rate": f"fund_{coin}"}),
            on="t", how="left")
    raw_cols = [f"fund_{c}" for c in COINS]
    missing = full[raw_cols].isna()
    if missing.any().any():
        bad = missing.any(axis=1)
        raise ValueError(
            "carry_v4: "
            f"{int(bad.sum())} bars have no funding row (first missing "
            f"t={full.loc[bad, 't'].iloc[0]}). Refresh data/funding/ "
            "and the SOL cache; never fill missing funding with zeros.")
    full = funding.add_trigger_columns(full)
    df = full[(full["t"] >= start_ms) & (full["t"] < end_ms)]
    df = df.reset_index(drop=True)
    df = backtest.add_signals(df)
    res = backtest.simulate(df)
    res_free = backtest.simulate(
        df, leg_change_cost=execution.SPOT_FREE_OPEN_CLOSE_USD)

    # Trigger stats: daily (00:00 UTC) evaluations inside the window.
    daily = df[df["t"] % (24 * 3600 * 1000) == 0]
    trig = {}
    for coin in COINS:
        trig[coin] = trigger.trigger_stats(
            daily[f"mean30d_{coin}"].to_numpy(dtype=float),
            daily[f"pos30d_{coin}"].to_numpy(dtype=float),
            daily[f"neg30d_{coin}"].to_numpy(dtype=float))
    print(f"\n## {label}: {utc(start_ms)} -> {utc(end_ms)} UTC "
          f"({res['bars']} bars)")
    print("| Coin | 30d-mean APR max | 30d-mean APR min | max +share | "
          "max -share | days trigger std | days trigger rev | "
          "hours deployed | funding $ | fees $ | net $ | net APR | "
          "APR std | APR rev |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for coin in COINS:
        pc = res["per_coin"][coin]
        t = trig[coin]
        print(f"| {coin} | "
              f"{t['max_mean_apr_pct']:.2f}% | {t['min_mean_apr_pct']:.2f}% | "
              f"{t['max_pos_share']:.2f} | {t['max_neg_share']:.2f} | "
              f"{t['days_trigger_std']} | {t['days_trigger_rev']} | "
              f"{pc['hours']} | {pc['funding_usd']:.2f} | "
              f"{pc['fees_usd']:.2f} | {pc['net_usd']:.2f} | "
              f"{pc['apr_pct']:.2f}% | {pc['apr_std_pct']:.2f}% | "
              f"{pc['apr_rev_pct']:.2f}% |")
    print(f"\nTotal: funding ${res['funding_earned_usd']:.2f}, "
          f"fees ${res['fees_usd']:.2f}, net ${res['net_usd']:.2f}, "
          f"opens {res['opens']}, closes {res['closes']}, "
          f"switches {res['switches']}, invested "
          f"{res['invested_hours']}/{res['bars']} coin-hours")
    print(f"Spot-free sensitivity (perp-maker only, same events): "
          f"fees ${res_free['fees_usd']:.2f}, "
          f"net ${res_free['net_usd']:.2f}")
    for coin in COINS:
        for ev in res["per_coin"][coin]["events"]:
            print(f"  {coin} {utc(ev[0])} {ev[3]}: {ev[1]} -> {ev[2]}")
    return {"window": [start_ms, end_ms], "bars": res["bars"],
            "trigger": trig, "per_coin": res["per_coin"],
            "total": {k: res[k] for k in (
                "funding_earned_usd", "fees_usd", "net_usd",
                "invested_hours", "opens", "closes", "switches")},
            "spot_free_total": {
                "fees_usd": res_free["fees_usd"],
                "net_usd": res_free["net_usd"]}}, df


def main():
    frames = load_funding_frames()
    for coin in COINS:
        f = frames[coin]
        print(f"{coin} funding: {len(f)} rows "
              f"{utc(int(f['t'].iloc[0]))} -> {utc(int(f['t'].iloc[-1]))}")
    print(f"\nTrigger: trailing-30d mean funding beyond "
          f"+/-{trigger.TRIGGER_MEAN_APR_PCT:.0f}% APR-equivalent "
          f"({trigger.TRIGGER_MEAN_RATE:.3e}/hr) with "
          f">{trigger.TRIGGER_POS_SHARE:.0%} of trailing 720h on the "
          f"same side, evaluated daily at 00:00 UTC.")
    print(f"Costs (honest maker): spot {execution.SPOT_MAKER_RATE * 1e4:.1f}bp "
          f"+ perp {execution.PERP_MAKER_RATE * 1e4:.1f}bp = "
          f"{execution.LEG_CHANGE_COST_RATE * 1e4:.1f}bp per leg change; "
          f"open/close ${execution.OPEN_CLOSE_COST_USD:.2f}, "
          f"switch ${execution.SWITCH_COST_USD:.2f}; "
          f"min hold {execution.MIN_HOLD_HOURS}h; notional "
          f"${execution.NOTIONAL:,.0f} per deployed coin.")

    main_res, _ = run_window(frames, START_MS, END_MS, "MAIN WINDOW (90d)")
    fals_res, _ = run_window(frames, FALS_START_MS, FALS_END_MS,
                             "FALSIFICATION WINDOW (v3 window, 60d)")

    # Gate: any coin clears 4.5% net APR, standard direction only.
    gate_passers = [c for c in COINS
                    if main_res["per_coin"][c]["apr_std_pct"] > GATE_APR_PCT]
    if gate_passers:
        verdict = (f"PASS ({', '.join(gate_passers)} clear(s) the "
                   f"{GATE_APR_PCT:.1f}% net-APR gate, standard direction, "
                   f"after all modelled costs)")
    else:
        deployed = sum(main_res["per_coin"][c]["hours"] for c in COINS)
        if deployed == 0:
            verdict = (f"FAIL (regime shortfall — the trigger never "
                       f"fired on any coin in 90 days: max 30d-mean APR "
                       f"across coins "
                       f"{max(main_res['trigger'][c]['max_mean_apr_pct'] for c in COINS):.2f}%, "
                       f"min "
                       f"{min(main_res['trigger'][c]['min_mean_apr_pct'] for c in COINS):.2f}%, "
                       f"vs the +/-{trigger.TRIGGER_MEAN_APR_PCT:.0f}% band; "
                       f"0 hours deployed, net $0.00)")
        else:
            verdict = (f"FAIL (no coin clears the {GATE_APR_PCT:.1f}% "
                       f"net-APR gate after all modelled costs; "
                       f"best standard APR "
                       f"{max(main_res['per_coin'][c]['apr_std_pct'] for c in COINS):.2f}%)")
    print(f"\nGATE VERDICT: {verdict}")

    result = {
        "main_window": main_res,
        "falsification_window": fals_res,
        "gate_apr_pct": GATE_APR_PCT,
        "trigger": {
            "mean_apr_pct": trigger.TRIGGER_MEAN_APR_PCT,
            "mean_rate_per_hour": trigger.TRIGGER_MEAN_RATE,
            "pos_share": trigger.TRIGGER_POS_SHARE,
            "neg_share": trigger.TRIGGER_NEG_SHARE,
            "window_hours": trigger.WINDOW_HOURS,
        },
        "costs": {
            "spot_maker_bp": execution.SPOT_MAKER_RATE * 1e4,
            "perp_maker_bp": execution.PERP_MAKER_RATE * 1e4,
            "leg_change_bp": execution.LEG_CHANGE_COST_RATE * 1e4,
            "round_trip_bp": execution.ROUND_TRIP_COST_RATE * 1e4,
            "open_close_usd": execution.OPEN_CLOSE_COST_USD,
            "switch_usd": execution.SWITCH_COST_USD,
            "min_hold_hours": execution.MIN_HOLD_HOURS,
            "notional_usd": execution.NOTIONAL,
        },
        "verdict": verdict,
    }
    with open(DEFAULT_RESULTS, "w") as fh:
        json.dump(result, fh, indent=2)
    print(f"\nresults written to {DEFAULT_RESULTS}")
    return result


if __name__ == "__main__":
    main()
