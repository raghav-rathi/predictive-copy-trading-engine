"""Backtest runner for the execution-layer A/B (batch 57).

Runs day_of_week_effect, hammer and pmo_price_momentum on the
batch-57 window t in [1773525600000, 1796565600000) =
2026-03-14 22:00 UTC -> 2026-12-06 14:00 UTC, under the three
cost models (taker 11bp, maker-naive 3bp, maker-haircut 9bp)
plus the 2bp/side-haircut sensitivity (7bp), and measures this
VM's REST latency to the Hyperliquid public API (10 samples).

Prints a 3 strategies x 3 cost models table (trades, win rate,
net $, gross $, fees $, PF, Sharpe, MaxDD), the sensitivity
rows, latency stats, and the graduation verdict per strategy.

Usage (from repo root):
    python3 strategies/execution_ab/run_backtest.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.execution_ab import ab, latency
from strategies.execution_ab.cost_models import (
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


def main() -> None:
    print(
        f"Execution A/B — window [{ab.START_MS}, {ab.END_MS}) = "
        "2026-03-14 22:00 UTC -> 2026-12-06 14:00 UTC, "
        "$10k/coin, funding OFF"
    )
    results = ab.run_ab()

    for slug in ab.STRATEGIES:
        print(f"\n{slug} (base taker net in own batch record: "
              f"${ab.PRIOR_TAKER_NET[slug]:,.2f} — different window, see BACKTEST.md)")
        for model in COST_MODELS:
            c = results[slug][model.name]["combined"]
            print(f"  {model.name:<14} {model.round_trip_bp:>4.0f}bp RT  {_fmt_cell(c)}")
        s = results[slug]["sensitivity"]["combined"]
        print(f"  {'sensitivity':<14} {SENSITIVITY_MODEL.round_trip_bp:>4.0f}bp RT  {_fmt_cell(s)}"
              f"   (haircut 2bp/side)")
        print(f"  graduation (net>0 under maker_haircut): "
              f"{results['graduation'][slug]}")

    # Latency: best effort — a network failure must not kill the
    # backtest output.
    print("\nLatency — REST POST https://api.hyperliquid.xyz/info "
          "(type allMids), n=10:")
    try:
        sample = latency.measure_once(n=10)
        st = sample.stats
        print(f"  samples_ms={[round(x, 1) for x in sample.samples_ms]}")
        print(f"  min={st['min']:.1f} median={st['median']:.1f} "
              f"p95={st['p95']:.1f} mean={st['mean']:.1f} max={st['max']:.1f} ms")
        latency_out = {"samples_ms": sample.samples_ms, "stats": st}
    except Exception as exc:  # noqa: BLE001 - report, don't crash
        print(f"  MEASUREMENT FAILED: {exc!r}")
        latency_out = {"error": repr(exc)}
    print(f"  WS ack timing: {latency.websocket_ack_timing()}")

    out = {
        slug: {
            model.name: results[slug][model.name]["combined"]
            for model in COST_MODELS
        } | {"sensitivity_haircut_2bp": results[slug]["sensitivity"]["combined"]}
        for slug in ab.STRATEGIES
    }
    out["graduation"] = results["graduation"]
    out["latency"] = latency_out
    print("JSON:" + json.dumps(out))


if __name__ == "__main__":
    main()
