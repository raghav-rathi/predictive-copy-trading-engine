# ARIMA(5,1,0) Forecast Direction — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| AR order / differencing | ARIMA(5,1,0): AR(5) on log returns | The spec: Box-Jenkins AR(5) on first-differenced log prices. |
| Fit window | 500 bars | ~3 weeks of hourly bars: long enough to estimate 6 coefficients, short enough to adapt. |
| Refit cadence | every 24 bars | Daily refit; the forecast always uses the 5 most recent returns between refits. |
| Forecast dead-band | +/-0.0005 | Keeps near-zero forecasts (where ARIMA spends most of its life) from trading noise. |
| EMA confirmation | EMA(50) | Price must already be on the trend side; the forecast alone is not trusted. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 550 | 500-bar fit window + margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped band +/-0.0005** | **2025** | **40.4%** | **-14507.66** | **0.61** | **9642.57** |
| Alt band +/-0.001 | 934 | 40.0% | -6464.17 | 0.67 | 4275.37 |
| Alt band +/-0.0002 | 3190 | 38.4% | -21922.33 | 0.55 | 13532.09 |

The wider dead-band loses less (-$6,464, PF 0.67) simply by
trading less (934 trades): fewer forecast flips, fewer churn
losses. The narrower band is worse on every metric (-$21,922,
PF 0.55, 3,190 trades). The pattern is monotonic in trade
count — trading this forecast less loses less, trading it more
loses more — which is what a no-edge signal looks like, not a
threshold to tune. Neither alternate was adopted.

## Spec decisions / ambiguities

1. **No statsmodels.** The AR part is numpy OLS (ridge-
   regularized normal equations, lambda 1e-8 of mean diagonal
   scale) because statsmodels is not installed. The ridge only
   keeps near-singular windows solvable; it does not change
   the fit.
2. **Forecast timing.** The forecast stored on bar i predicts
   r_{i+1} from returns through bar i. The signal on bar i
   therefore uses a forecast of the *next* bar, executed at
   bar i+1's open — the forecast and the execution are aligned
   on the same bar, with no lookahead.
3. **Entries are level-based.** The condition is re-checked
   every bar; the harness holds one position at a time, so a
   standing condition does not stack entries. After a stop or
   signal exit, a still-true condition re-enters on the next bar.
4. **Exit is sign-change OR EMA side.** A long exits when the
   forecast turns negative *or* price drops below EMA(50),
   whichever comes first.
5. **First forecast at bar 500.** No forecast exists before the
   first 500-bar fit; warmup 550 covers this in the harness.

## What the exits actually did

Shipped run (2,025 trades): 1,743 trades ended on the signal
exit (forecast sign change / EMA cross) and only 282 on the
harness stop / trail. The forecast flips sign within a few
bars of most entries, so the signal exit — meant to be a
smart exit — is the churn engine. The stop rarely gets a
chance to work because the trade is already closed at a small
loss.

No bug fixes requiring re-runs, no PnL-selected tuning.
