# Cost Breakeven — how wrong can the 9bp cost model be?

Batch 61 is falsification/robustness: the copy thesis closed in
batch 60, and the two registry winners (`day_of_week_effect`,
`hammer`) sit in forward paper graded under the maker-with-
adverse-selection-haircut model (**9bp round trip**: 1.5bp maker
fee + 3bp haircut per side). This unit sweeps the round-trip cost
from 0 to 60bp and finds where each book's net PnL crosses zero.

**Cost split:** the maker fee is held fixed at 1.5bp/side (a known
exchange schedule); the slippage/haircut term absorbs all the
uncertainty: `slippage_bp_per_side = RT_bp/2 − 1.5`. Below 3bp RT
the implied slippage is negative (better-than-mid fill) — a curve
anchor, not a fill claim. 11bp RT is the taker-equivalent total.

## Gate

Fixed before running (see `CALIBRATION.md`): cost-robust only if
combined breakeven **>= 25bp** AND each underlying **>= 15bp**.

## Result (honest summary)

- **Gate: PASS, by a wide margin.** Breakeven RT cost:
  `day_of_week_effect` **45.29bp**, `hammer` **45.71bp**, combined
  **45.44bp** — ~5.0x the 9bp haircut model (margin of safety
  ~+36.4bp combined) and ~4.1x taker-equivalent 11bp.
- Expectancy at 9bp: **+43.2bp/trade** combined (dow +43.1, hammer
  +43.4); at 11bp: **+41.2bp/trade**. Gross edge is ~52.2bp/trade —
  these are slow, large-move books (avg entry notional ~$8.2k on
  $10k books, ~24–120 bar holds), not 1–3bp/trade churn, which is
  exactly why cost is not their binding constraint.
- **The caveat that matters:** both underlyings were *selected* as
  the best of hundreds of strategies on overlapping data, so the
  gross edge — and every breakeven here — is upward-biased by
  selection. This test shows the winners are not a cost-model
  artifact; it does not show the edge is real. Forward paper
  remains the arbiter. Per-coin, hammer/BTC is the weak leg
  (+5.3bp/trade expectancy at 9bp) — the combined margin is
  carried by ETH books.
- Full sweep table and verdict in `BACKTEST.md`.

## Files

- `risk.py` — fee-fixed / slippage-varied RiskConfigs per RT target.
- `sweep.py` — trade summarisation (incl. bp/trade expectancy),
  breakeven interpolation, margin of safety, gate.
- `run_cost_breakeven.py` — re-runs both underlyings × 3 coins at
  each grid cost (0–60bp step 3, +11bp, 0.5bp refinement in the
  sign-change bracket), writes `results.json`.
- `test_cost_breakeven.py` — 21 unit tests, synthetic, no cache.
- `BACKTEST.md` — real numbers. `CALIBRATION.md` — gate and design
  fixed a priori.

## Sources

- Repo ledger `AGENTS.md`: fee math, graduation rule (survive the
  haircut model), winners registry.
- `strategies/cascade_filter_v2/` (batch 60): the 9bp/11bp cost
  models and "none"-variant books this sweep reprices.
