# Calibration — cost_curve_winners (batch 63)

## Question

How much round-trip cost can the pooled registry winners
(`day_of_week_effect` + `hammer`) absorb before net PnL crosses
zero — measured on a fine grid around realistic costs, and
reconciled against batch 61's `cost_breakeven` print of 45.44bp
RT combined?

## Gate — pre-registered BEFORE any results were computed

PASS only if the combined breakeven round-trip cost is
≥ 15bp (the ledger's honest-cost hurdle for new 1h work).
Per-underlying breakevens are reported alongside; a combined
PASS carried by one underlying is stated, not hidden. If net is
already nonpositive at 0bp, or the curve is non-monotone enough
that "the" breakeven is ill-defined, that is reported as-is and
the gate fails / is qualified accordingly.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1797084000000), 2026-03-14 22:00 UTC → 2026-12-12 14:00 UTC excl. | Batch-63 fixed window; same start as batches 57–62. Batch 61 ended 1796911200000 (2026-12-10 14:00 UTC excl.), so this window adds ~48 hourly bars/coin. |
| Primary grid (RT bp) | 0, 3, 5, 7, 9, 11, 15, 20, 30 | Fine around the realistic band: 3 = naive maker, 9 = maker-haircut graduation model, 11 = taker-equivalent total, 15 = ledger hurdle, 30 = 3.3× graduation cost. |
| Cost split | Maker fee fixed 1.5bp/side; slippage/haircut per side = RT/2 − 1.5bp (negative below 3bp RT = better-than-mid anchor, not a fill claim). Reused verbatim from `cost_breakeven/risk.py`. | Identical split to batch 61 so the reconciliation isolates window, not model. The harness only sees fee+slippage per side = RT/2, so any split with the same sum gives identical net — split choice cannot move the breakeven. |
| Breakeven | Linear interpolation of combined net vs RT bp across the sign-change bracket | Same estimator as batch 61 (`cost_breakeven.sweep.breakeven_rt_bp`, reused). |
| Bracket extension (pre-registered) | If net is still positive at 30bp (batch 61 says it will be), extend at 35, 40, 45, 50bp, then 0.5bp refinement inside the sign-change bracket, purely to bracket the interpolation | The primary grid is the deliverable curve; extension points exist only so breakeven is interpolated, not extrapolated. Labelled as extension in results. |
| Reconciliation run (pre-registered) | Recompute the combined breakeven on batch 61's exact window (end 1796911200000) with this runner | If it reproduces ≈45.44bp, any batch-63 difference is window extension + compounding only; if it does not, the model/runner difference is named instead of hand-waved. |
| Metrics per grid point | trades, win%, net, gross, fees, PF, Sharpe, maxDD, expectancy ($ and bp/trade) — combined; net/PF/expectancy per underlying | Full rerun per cost (sizing re-compounds), not a linear fee subtraction on fixed trades. Trade count should be cost-invariant (costs do not gate entries in the harness); any change is flagged. |
| Funding | Off, $10k/coin per underlying | Matches batches 61–62. |

## Mandatory caveats

- Selection bias (batch 61): breakeven measured on the data the
  winners were selected from overstates OOS cost tolerance.
  45bp in-sample does not mean 45bp live.
- The sweep reprices a fixed signal/exit book; a real venue
  charging 30bp RT would also change fills, queue position and
  adverse selection in ways a per-side rate cannot express.
- Gross expectancy ~52bp/trade (batch 61) is why breakeven is
  far above realistic costs; the binding risks are selection
  bias and concentration (batch 62 leave-one-out), not fees.
  This unit bounds the fee question; it does not re-litigate
  those.

## What was NOT tuned

Grid, split, estimator, window, and the 15bp gate were fixed
before running. Extension/refinement points follow the
pre-registered bracket rule, not the shape of the results.

## Outcome (recorded after the run; gate above unchanged)

**PASS.** Combined breakeven **47.47bp RT** (dow 48.47bp,
hammer 45.71bp), ≥ 15bp hurdle by 3.2×; net at 9/11/15/30bp =
+$10,853.60 / +$10,236.80 / +$9,021.54 / +$4,673.98, 351 trades
at every grid point, monotone decreasing. Reconciliation:
identical split/estimator to batch 61 (reused verbatim); this
runner on batch 61's window reproduces 45.438bp and its 9bp net
to the cent, so the +2.03bp vs batch 61's 45.44bp is purely
the Dec 10→12 window extension — 3 new dow trades (+$686.51 at
9bp; hammer unchanged, breakeven unchanged). Fees are not the
binding risk; selection bias and concentration are.
