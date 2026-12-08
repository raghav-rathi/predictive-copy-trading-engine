"""Backtest runner for the execution-layer A/B v2 (batch 59).

Runs day_of_week_effect, hammer and pmo_price_momentum on the
batch-59 extended window t in [1773525600000, 1796738400000) =
2026-03-14 22:00 UTC -> 2026-12-08 14:00 UTC, under the three
cost models (taker 11bp, maker-naive 3bp, maker-haircut 9bp)
plus the 2bp/side-haircut sensitivity (7bp), re-measures this
VM's REST latency to the Hyperliquid public API (20 samples),
and measures WebSocket feed latency (subscribe -> first
message / first trade, server-timestamp vs local-receipt
delay distribution over ~60s, subscribe-only, no orders).

Prints a 3 strategies x 3 cost models table (trades, win rate,
net $, gross $, fees $, PF, Sharpe, MaxDD), the sensitivity
rows, latency stats, and the graduation verdict per strategy.
Writes results.json next to this file.

Usage (from repo root):
    python3 strategies/execution_ab_v2/run_ab.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.execution_ab_v2 import ab, latency
from strategies.execution_ab_v2.cost_models import (
    COST_MODELS,
    SENSITIVITY_MODEL,
)


def _fmt_cell(c: dict) -> str:
    pf = c["profit_factor"]
    pf_s = "inf" if pf == float("inf") else f"{pf:.2f}"
    return (
        f"trades={c['trades']:>5} win%={100 * c['win_rate']:5.1f} "
        f"net=${c['net_pnl_usd']:>10.2f} gross=${c['gross_pnl_usd']:>10.2f} "
        f"fees=${c['total_fees_usd']:>9.2f} PF={pf_s:>5} "
        f"Sharpe={c['sharpe']:6.2f} MaxDD={c['max_dd_pct']:6.1f}%"
    )


def _fmt_stats(st: dict | None) -> str:
    if st is None:
        return "n=0 — no server timestamps in this channel (unmeasured, not zero)"
    return (f"n={st['count']} min={st['min']:.1f} median={st['median']:.1f} "
            f"p95={st['p95']:.1f} mean={st['mean']:.1f} max={st['max']:.1f} ms")


def main() -> None:
    print(
        f"Execution A/B v2 — window [{ab.START_MS}, {ab.END_MS}) = "
        "2026-03-14 22:00 UTC -> 2026-12-08 14:00 UTC, "
        "$10k/coin, funding OFF"
    )
    results = ab.run_ab()

    for slug in ab.STRATEGIES:
        print(f"\n{slug} (batch-57 haircut net on window ending 2026-12-06: "
              f"${ab.PRIOR_HAIRCUT_NET[slug]:,.2f} — different window, see BACKTEST.md)")
        for model in COST_MODELS:
            c = results[slug][model.name]["combined"]
            print(f"  {model.name:<14} {model.round_trip_bp:>4.0f}bp RT  {_fmt_cell(c)}")
        s = results[slug]["sensitivity"]["combined"]
        print(f"  {'sensitivity':<14} {SENSITIVITY_MODEL.round_trip_bp:>4.0f}bp RT  {_fmt_cell(s)}"
              f"   (haircut 2bp/side)")
        print(f"  graduation (net>0 under maker_haircut): "
              f"{results['graduation'][slug]}")

    # REST latency: best effort — a network failure must not kill
    # the backtest output.
    print("\nLatency — REST POST https://api.hyperliquid.xyz/info "
          "(type allMids), n=20:")
    try:
        sample = latency.measure_once(n=20)
        st = sample.stats
        print(f"  samples_ms={[round(x, 1) for x in sample.samples_ms]}")
        print(f"  {_fmt_stats(st)}")
        rest_out = {"samples_ms": sample.samples_ms, "stats": st}
    except Exception as exc:  # noqa: BLE001 - report, don't crash
        print(f"  MEASUREMENT FAILED: {exc!r}")
        rest_out = {"error": repr(exc)}

    # WS feed latency: subscribe-only, ~60s, no orders ever.
    print("\nLatency — WebSocket wss://api.hyperliquid.xyz/ws "
          "(allMids + trades BTC/ETH/HYPE, ~60s, subscribe-only):")
    ws_out = latency.measure_ws(duration_s=60.0)
    if ws_out["measured"]:
        print(f"  subscribe->first message: "
              f"{ws_out['subscribe_to_first_message_ms']:.1f} ms")
        print(f"  subscribe->first trade: "
              f"{ws_out['subscribe_to_first_trade_ms']:.1f} ms")
        print(f"  messages: {ws_out['messages_received']} received, "
              f"{ws_out['messages_with_timestamp']} with server timestamps")
        print(f"  clock skew (server - local): "
              f"{ws_out['clock_skew_s']:+.3f} s — {ws_out['clock_skew_note']}")
        for label in ("trades", "allMids", "all"):
            print(f"  delay raw {label:<7} {_fmt_stats(ws_out['delays_raw_ms'][label])}")
            print(f"  delay corr {label:<6} "
                  f"{_fmt_stats(ws_out['delays_corrected_ms'][label])}")
        tail = ws_out["tail_trades_corrected"]
        print(f"  late-delivery tail (trades, skew-corrected): "
              f"{tail['count_over_2s']}/{tail['total']} over 2s, "
              f"max={tail['max_ms']:.1f} ms" if tail["max_ms"] is not None
              else "  late-delivery tail: no timestamped trades")
    else:
        print(f"  MEASUREMENT FAILED: {ws_out['error']}")
    print(f"  WS order-ack timing: {latency.websocket_ack_timing()}")

    out = {
        "window": {"start_ms": ab.START_MS, "end_ms": ab.END_MS},
        "batch": 59,
        "strategies": {
            slug: {
                model.name: results[slug][model.name]
                for model in COST_MODELS
            } | {"sensitivity_haircut_2bp": results[slug]["sensitivity"]}
            for slug in ab.STRATEGIES
        },
        "graduation": results["graduation"],
        "latency": {"rest": rest_out, "ws": ws_out},
    }
    out_path = os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as fh:
        json.dump(out, fh, indent=2)
    print(f"\nWrote {out_path}")
    print("JSON:" + json.dumps(out))


if __name__ == "__main__":
    main()
