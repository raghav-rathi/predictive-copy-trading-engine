# Calibration — cascade_filter_v2

## Thresholds fixed a priori (no PnL tuning)

The cascade definition is inherited unchanged from batch 57
(`strategies/cascade_standaside/indicators.py`): range
`> 3 × ATR(14)`, volume `> 2 × trailing-20-bar median`,
`|close − open| > 1.5 × ATR(14)`. Nothing about the definition
was re-tuned.

| Parameter | Value | Why |
|---|---|---|
| Refined stand-aside window | 3 bars | The review's second-wave clustering is a ~1-hour effect; 3 bars covers the cascade bar plus its immediate echo. The 6-bar blanket window idled entries for a full quarter-day and, on hammer, vetoed a winner. Shorter + directional is the mechanism the review proposed, not a PnL sweep. |
| Direction condition | veto only when the cascade is AGAINST the entry | A cascade against your entry means you are buying into a forced sell-off (or selling into a forced squeeze) — the adverse-selection case. A cascade with your entry is price moving your way; vetoing it throws away momentum. This is a mechanism argument, written down before the run. |
| Markout horizon | 6 bars | Matches the batch-57 stand-aside window: the markout measures what the vetoed trade would have done over exactly the window it was kept out of. |
| Cost model (primary) | maker + adverse-selection haircut, 9bp RT | The ledger's graduation model. 0.015% maker fee/side + 0.03% haircut/side, the haircut booked as slippage (Albers et al., arXiv 2502.18625: maker fills carry negative drift). |
| Cost model (sensitivity) | taker, 11bp RT | 0.045% fee + 0.01% slippage per side — the house standard. Reported alongside, not tuned to. |

## Gate fixed before running

The refined dir3 rule beats BOTH blanket6 and no-filter on
combined net (dowe + hammer) under the haircut model. The gate is
on the combined number only, because the two underlyings are the
ledger's two registry winners and the question is whether the
refined rule is a better *general* filter than the blanket rule.

## What was NOT tuned

- No threshold was swept against PnL (no 2/4/5-bar variants, no
  per-coin windows, no direction-asymmetry variants beyond the
  single mechanism rule).
- No change to either underlying's entries, exits, sizing, stops,
  trails, max holds, fees or slippage — the overlay only ANDs the
  entry columns with NOT(veto).
- The markout measurement is reported as measured; the toxic /
  aligned split was not re-cut after seeing the first numbers.
- The gate was written before the run; the $47 combined margin is
  reported as the noise-level result it is, not rounded up into a
  finding (see BACKTEST.md).

## What would count as tuning (and was not done)

Sweeping the window (2/3/4/5/6 bars) or the direction condition to
maximise combined net, picking the rule per strategy after seeing
the split (blanket for dow, dir3 for hammer), or re-defining
"toxic" after the markouts came back positive. Any future batch
that revisits this overlay must justify threshold changes from the
mechanism or the markout measurement, not from the PnL table.
