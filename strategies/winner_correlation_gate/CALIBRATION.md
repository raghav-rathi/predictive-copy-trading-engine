# Calibration — winner_correlation_gate (batch 64)

## Question
Batch 62's volatility gate PASSED; batch 63's trend gate FAILED.
This tests a cross-coin regime axis: correlation. Are the
registry winners' (day_of_week_effect + hammer) entries better
in a diversified regime — mean pairwise BTC/ETH/HYPE correlation
below its own expanding median — than ungated? When coins move
as one, three positions are really one bet; when correlation is
low, the book is genuinely diversified. Conditional audit of
existing winners, not a new strategy; the diagnostic
allowed/vetoed split must not be double-counted alongside either
book.

## Gate — pre-registered BEFORE any results were computed
PASS requires BOTH, primary cost model (maker-with-haircut,
9bp RT), combined book, correlation-gated vs ungated:
1. Gated expectancy > ungated expectancy.
2. Gated net >= 50% of ungated net.
Anything else is FAIL. Trade retention and the rho distribution
are reported but are not gate conditions. If high-correlation
(vetoed) entries carry the better expectancy, that is reported
two-sided as the finding; the gate direction is NOT flipped
after seeing numbers.

## Design fixed a priori
| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1797170400000) | Batch-64 window; candles fresh to Dec 13. |
| Cost models | haircut 9bp RT primary, taker 11bp sensitivity; cascade_filter_v2 configs | Same as batches 62-63, comparable. |
| Correlation variable | Rolling 168h pairwise Pearson correlation of BTC/ETH/HYPE 1h log returns (3 pairs, min_periods=168), mean pairwise rho | One week of hourly returns; standard. |
| Timing | Rho shifted 1 bar: the mask on signal bar t uses the rolling window ending at t-1 | Causal with a bar to spare; no same-bar information. |
| Gate rule | Entry allowed only if shifted rho < expanding median of shifted rho (strict; equality vetoes), expanding median min_periods=168 | "Diversified regime" definition, fixed. |
| Warmup | Rho or its expanding median undefined: entry vetoed (stand aside) | Same convention as vol/trend gates; ~335 bars. |
| Scope | One global mask by timestamp, applied to all coins/underlyings | Correlation is a market-wide variable. |
| Mechanics | long_entry/short_entry masked before run_backtest; exits/stops/sizing untouched; full rerun | Occupancy re-compounds; gated != allowed subset of ungated. Both reported, labelled. |
| Diagnostic | Ungated trades split allowed vs vetoed by signal-bar mask | Partitions the ungated book; never double-counted. |

## Mandatory caveats
- Selection bias (batch 61) applies: winners picked from ~670
  strategies on overlapping data; a correlation effect here is a
  hypothesis for forward paper, not proven improvement.
- Correlation correlates with volatility (batch 62 axis):
  high-rho periods are usually high-vol. No claim of independent
  effects.
- The ~335-bar warmup veto removes early gated entries only;
  underlyings' own warmups are 30/60 bars.
- Coins aligned by timestamp (inner join of returns); HYPE
  starts 2 bars after BTC/ETH in this window.

## What was NOT tuned
No window (168h), threshold (expanding median), direction
(low-rho), shift (1 bar), cost model, or gate threshold chosen
after seeing results. Underlyings untouched.

## Outcome (recorded after the run; gate above unchanged)
**FAIL on both conditions.** Gated expectancy $18.84 vs ungated
$30.92; net retention 27.4% (<50%); trade retention 45.0%,
gated 158/351 trades. Rho (shifted): mean 0.702, median 0.696,
p10 0.589, p90 0.811, >0.5 on 99.7% of bars; allowed 42.1% of
bars. Two-sided: vetoed (high-rho) entries carry the better
expectancy on both underlyings ($38.09 vs $22.07 combined) —
opposite the hypothesis; gate direction NOT flipped.
