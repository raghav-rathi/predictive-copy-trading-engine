# Kalman Filter Trend Following — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Process noise Q | 0.01 | Small state noise: the latent level drifts slowly, so the filter smooths rather than chases. |
| Measurement noise R | 1.0 | Fixed a priori per the spec; with Q = 0.01 the steady-state gain is K ~ 0.09 (see below). |
| Initial P0 | 1.0 | Start at the measurement-noise scale; the filter converges within a few dozen bars. |
| SMA of filter | 20 bars | The filter's own momentum line: a 20-bar average of a ~21-bar-equivalent smoother. |
| Entry | filter crosses its SMA AND close is on the filter's side | The spec: cross for momentum, price confirmation so the filter is not traded while price is already against it. |
| Exit | close crosses back through the filtered line | The spec: price crossing the filter is faster than waiting for the filter/SMA cross to reverse. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | SMA(20) needs 20 bars; 30 gives margin and covers filter convergence. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (Q=0.01, SMA 20)** | **645** | **30.9%** | **-3306.48** | **0.87** | **4956.44** |
| Alt Q=0.1 (faster) | 1036 | 27.4% | -9408.55 | 0.68 | 7258.83 |
| Alt SMA=10 | 948 | 28.3% | -4478.15 | 0.87 | 7225.68 |

Both alternates are worse: a faster filter (Q=0.1, K ~ 0.24)
chases noise and trades 60% more often for a much bigger
loss; a shorter SMA line whipsaws similarly. Neither was
adopted — and neither rescues the strategy, which loses on
the shipped configuration too.

## Spec decisions / ambiguities

1. **Steady-state gain.** Solving P = P*R/(P+R) + Q with
   Q = 0.01, R = 1.0 gives P ~ 0.10 and K = P/(P+R) ~ 0.09.
   The filter is therefore roughly a 21-bar EMA smoother.
   Because the filter is linear, this gain is independent of
   the coin's price scale; only the transient (first ~30
   bars, inside warmup) differs by coin.
2. **Q and R are absolute, not ATR-scaled.** The spec fixes
   them a priori; no per-coin scaling was applied. A
   volatility-scaled variant would be a different strategy.
3. **Entry needs both conditions.** The filter crossing its
   SMA is not enough: the close must also be above the
   filter for a long (below for a short). A cross that fires
   while price is already on the wrong side of the filter is
   ignored.
4. **Exit is price-only.** The long exits when the close
   crosses below the filtered line, even if the filter is
   still above its SMA. This is the faster exit by design.
5. **Initialisation.** x0 = first close, P0 = 1.0. The
   filter value on bar 0 equals the first close exactly
   only up to the first update; warmup 30 covers convergence.

## What the exits actually did

Shipped run (645 trades): 367 trades ended on the harness
stop / trail and 278 on the signal exit (price crossing back
through the filter) — the most balanced exit mix in batch
54. The loss is therefore in the entries, not the exit
timing: the filter/SMA cross fires late, after the move's
fast leg, and the position then mean-reverts into the stop
or the price-cross exit.

No bug fixes requiring re-runs, no PnL-selected tuning.
