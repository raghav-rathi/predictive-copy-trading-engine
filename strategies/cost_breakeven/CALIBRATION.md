# Calibration — cost_breakeven (batch 61, gate fixed BEFORE running)

## Question

The copy thesis closed in batch 60; the two registry winners
(`day_of_week_effect`, `hammer`) survive only as forward-paper
candidates graded under the maker-with-adverse-selection-haircut
model (9bp round trip). This unit asks the falsification question:
**how wrong can the 9bp cost assumption be before the winners stop
being winners?** It sweeps the round-trip cost and finds the
breakeven cost at which net PnL crosses zero.

## Gate fixed before running

The book is **cost-robust only if ALL of**:

- combined (dow + hammer) breakeven round-trip cost **>= 25bp**, AND
- `day_of_week_effect` breakeven **>= 15bp**, AND
- `hammer` breakeven **>= 15bp**.

Rationale, written before seeing any number: 25bp is ~2.8x the 9bp
haircut model and ~2.3x the 11bp taker model — a margin that would
survive the haircut being badly underestimated (e.g. true adverse
selection 3x the modelled 3bp/side). 15bp per underlying is above
taker costs with headroom, so neither leg may be a knife-edge
artifact of the maker assumption. Anything below these bars is
reported as NOT robust, however positive the 9bp net is.

## Sweep design (fixed a priori)

| Parameter | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796911200000), 2026-03-14 22:00 UTC → 2026-12-10 14:00 UTC excl. | Batch-61 fixed window; cache BTC/ETH 6,496 bars, HYPE 6,494. |
| Underlyings | `day_of_week_effect`, `hammer`, each under its OWN RiskConfig (stops/trails/max-hold/sizing unchanged) | Only the cost rates move; entries/exits are the shipped registry configs, no re-tuning. |
| Coins / capital | BTC, ETH, HYPE; $10k per coin per strategy | Same as cascade_filter_v2 (batch 60). |
| Cost split | Maker fee **fixed at 1.5bp/side** (0.015%); slippage/haircut per side varied to hit the round-trip target: `slippage_bp_per_side = RT_bp/2 − 1.5` | The fee is a known exchange schedule; the haircut is the uncertain term, so the sweep loads all uncertainty onto it. At RT < 3bp the implied slippage is negative (a better-than-mid fill / rebate) — those points are curve anchors, not claims that such fills exist. |
| Grid | RT 0, 3, 6, …, 60bp (step 3bp), plus exactly 11bp (taker reference; 9bp is already on-grid), then 0.5bp refinement inside each sign-change bracket | Coarse-to-fine; refinement rule fixed here, not chosen after seeing where the crossing is. |
| Breakeven | Linear interpolation of net PnL vs RT bp between the bracketing refined points | Net is near-linear in cost (trade set is price-driven); interpolation error is second-order. |
| Expectancy bp/trade | Mean over trades of `net_pnl / entry_notional × 10^4` (entry notional = entry_px × qty) | Per-trade edge in the same units as the cost hurdle. |
| Margin of safety | Breakeven − 9bp (bp) and breakeven / 9 (multiple) | Distance from the graduation model to zero. |
| Funding | Off (`use_funding=False`) | Matches batch 57–60 winner grading. |

## What was NOT tuned

- No entry/exit/sizing parameter of either underlying was touched.
- The gate thresholds (25/15/15bp) and grid were fixed in this file
  before the runner was executed.
- The breakeven is a property of this window and these two
  *selected* winners: both were picked as the best of hundreds of
  strategies on overlapping data, so their gross edge — and hence
  every breakeven below — is upward-biased by selection. A pass
  here is necessary, not sufficient; forward paper remains the
  arbiter. This caveat is part of the verdict, not a footnote.
