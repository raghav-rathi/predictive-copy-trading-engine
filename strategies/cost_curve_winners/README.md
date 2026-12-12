# cost_curve_winners (batch 63)

Fine round-trip cost curve for the pooled registry winners
(`day_of_week_effect` + `hammer`): primary grid 0, 3, 5, 7, 9,
11, 15, 20, 30bp RT, full rerun per cost (sizing re-compounds),
breakeven by linear interpolation across a pre-registered
bracket extension (35–50bp + 0.5bp refinement).

Cost split identical to batch 61's `cost_breakeven`: maker fee
fixed 1.5bp/side, slippage/haircut per side = RT/2 − 1.5bp
(9bp RT = maker-haircut graduation model; 11bp = taker-equivalent
total; 0bp = better-than-mid anchor, not a fill claim). The
harness sees only the per-side sum RT/2, so the split cannot
move the breakeven.

Gate pre-registered in `CALIBRATION.md`: PASS only if combined
breakeven ≥ 15bp RT (ledger hurdle). **Result: PASS — breakeven
47.47bp combined** (dow 48.47bp, hammer 45.71bp), reconciled
against batch 61's 45.44bp in `BACKTEST.md`: same model, the
difference is entirely the Dec 10→12 window extension.

Window: t in [1773525600000, 1797084000000) (2026-03-14 22:00 UTC
→ 2026-12-12 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE,
$10k/coin per underlying, funding off, paper only.

Run: `python3 strategies/cost_curve_winners/run_cost_curve_winners.py`
Tests: `python3 -m unittest strategies.cost_curve_winners.test_cost_curve_winners`
