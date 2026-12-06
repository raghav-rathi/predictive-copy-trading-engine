# Calibration — cascade_standaside

## Thresholds fixed a priori (no PnL tuning)

Every number below was chosen from the mechanism and the review
before any backtest was run. Nothing was adjusted after seeing
results.

| Parameter | Value | Why |
|---|---|---|
| Range multiple | `3 × ATR(14)` | A cascade is a multi-sigma range blowout, not ordinary volatility. 3× ATR is the standard "extreme bar" cut; 2× would fire on routine trend bars, 4× would catch almost nothing on 1h crypto. |
| Volume multiple | `2 × trailing-20-bar median volume` | Forced liquidations print volume as well as range. Median (not mean) over 20 bars so a single prior cascade does not inflate the baseline. |
| Body multiple | `1.5 × ATR(14)` | The bar must actually *move* directionally — a long-range doji is a wick sweep, not a cascade. 1.5× keeps the bar's net move large relative to normal volatility. |
| ATR window | 14 | House standard (Wilder ATR(14), `strategies.base.atr`). |
| Volume median window | 20 bars | ~One day of 1h bars; long enough to be stable, short enough to track regime. |
| Stand-aside window | 6 bars | The review's continuation claim is framed on the post-cascade hour(s); QuantumFlow's second-wave clustering is a ~1-hour effect. 6 bars (6 hours) covers the first wave plus its immediate echo without idling the strategy for a day. |

## The 6-bar window, in harness terms

The harness executes a signal from bar `i` at bar `i+1`'s open.
`stand_aside` is True on the cascade bar and the 5 bars after it,
so executions are suppressed on exactly the 6 bars after the
cascade bar. The cascade bar's own entry signal is vetoed because
it would execute one bar after the cascade — inside the window.

## What was NOT tuned

- No threshold was swept against PnL. The three multiples
  (3× / 2× / 1.5×) and the 6-bar window were written down first
  and run once.
- No per-coin thresholds: the same definition runs on BTC, ETH
  and HYPE.
- No direction asymmetry: up- and down-cascades suppress entries
  identically (both directions).
- No change to either underlying's entries, exits, sizing, stops,
  trails, max holds, fees or slippage — the overlay only ANDs the
  entry columns with `NOT(stand_aside)`. The with/without
  comparison therefore isolates the veto itself.
- The continuation-rate check (fraction of cascade bars where the
  close 6 bars later is further in the cascade direction) is a
  measurement, not a fitted parameter; it is reported as measured
  against the review's ~44% claim.

## What would count as tuning (and was not done)

Sweeping any multiple or the window length to maximise net PnL,
picking the window per coin, suppressing only one direction, or
re-running with different thresholds after seeing the first
result. If a future batch revisits this overlay, any threshold
change must be justified from the mechanism (or from the
continuation measurement), not from the PnL table.
