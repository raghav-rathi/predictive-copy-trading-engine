# Calibration — winner_volume_gate (batch 64)

## Question
Batch 62's volatility gate PASSED (low-vol entries carry better
expectancy); batch 63's trend gate FAILED (the two winners pull
opposite ways on trend). This tests a third regime axis: volume.
Are the registry winners' (day_of_week_effect + hammer) entries
better in a high-volume regime — trailing-24h mean volume above
its own expanding median — than ungated? Conditional audit of
existing winners, not a new strategy; the diagnostic
allowed/vetoed split must not be double-counted alongside either
book.

## Gate — pre-registered BEFORE any results were computed
PASS requires BOTH, primary cost model (maker-with-haircut,
9bp RT), combined book, volume-gated vs ungated:
1. Gated expectancy > ungated expectancy.
2. Gated net >= 50% of ungated net.
Anything else is FAIL. Trade retention is reported but is not a
gate condition. If vetoed (low-volume) entries carry the better
expectancy, that is reported two-sided as the finding; the gate
direction is NOT flipped after seeing numbers.

## Design fixed a priori
| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1797170400000) | Batch-64 window; candles fresh to Dec 13. |
| Cost models | haircut 9bp RT primary, taker 11bp sensitivity; cascade_filter_v2 configs | Same as batches 62-63, comparable. |
| Volume variable | Trailing-24h mean volume per coin (rolling 24, min_periods=24) vs expanding median of that series up to and including the signal bar | Causal; expanding, never full-sample. |
| Gate rule | Entry allowed only if trailing-24h mean volume > expanding median (strict; equality vetoes) | "High-volume regime" definition, fixed. |
| Warmup | Fewer than 168 bars of history (bar index < 168): entry allowed | Per spec; a week of history before the median is trusted. |
| Timing | Read on signal bar (last completed bar before next-open entry) | Causal; entry bar volume would be lookahead. |
| Mechanics | long_entry/short_entry masked before run_backtest; exits/stops/sizing untouched; full rerun | Occupancy re-compounds; gated != allowed subset of ungated. Both reported, labelled. |
| Diagnostic | Ungated trades split allowed vs vetoed by signal-bar mask | Partitions the ungated book; never double-counted. |

## Mandatory caveats
- Selection bias (batch 61) applies: winners picked from ~670
  strategies on overlapping data; a volume effect here is a
  hypothesis for forward paper, not proven improvement.
- Volume correlates with volatility (batch 62 axis): a pass here
  may be the vol effect in disguise, or its opposite. No claim of
  independent effects.
- Per-coin volume units differ; the expanding-median comparison
  is within-coin only, so units cancel.
- Warmup-allowed entries (first 168 bars) are in both books and
  in the diagnostic "allowed" bucket.

## What was NOT tuned
No window (24h), threshold (expanding median), direction
(high-volume), warmup (168), cost model, or gate threshold
chosen after seeing results. Underlyings untouched.

## Outcome (recorded after the run; gate above unchanged)
**FAIL (narrowly).** Gated expectancy $34.53 vs ungated $30.92
(condition 1 met); net retention 48.0% (<50%, condition 2
missed); trade retention 43.0%, gated 151/351 trades.
Two-sided per underlying (diagnostic): dow allowed $40.49 vs
vetoed $24.58; hammer allowed $29.78 vs vetoed $30.19 — volume
is a dow-only axis, not shared like batch-62 vol. Gate direction
and thresholds not adjusted after seeing numbers.
