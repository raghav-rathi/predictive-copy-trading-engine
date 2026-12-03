# Kalman Filter Trend Following

A 1-D Kalman filter treats the close as a noisy observation
of a latent price level that follows a random walk (process
noise Q = 0.01, measurement noise R = 1.0, both fixed a
priori). The filtered line is the trend; the system trades
the filter crossing its own 20-bar SMA, with price
confirmation.

## Rules

- **Filter:** random-walk state, x0 = first close, P0 = 1.0.
  Steady-state gain K ~ 0.09 (P ~ 0.10), so the filtered line
  behaves like a ~21-bar EMA smoother regardless of the
  coin's price scale — the gain is scale-free because the
  filter is linear in price.
- **Long entry:** filtered price crosses above its own 20-bar
  SMA AND the close is above the filtered price.
- **Short entry:** filtered price crosses below its own
  20-bar SMA AND the close is below the filtered price.
- **Long exit:** close crosses back below the filtered price.
- **Short exit:** close crosses back above the filtered price.
- The exit is price alone crossing the filtered line, which
  is faster than waiting for the filter/SMA cross to reverse.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars (SMA(20) needs 20 bars, plus margin).

All computation is causal: the filter on bar i uses closes
through bar i only.

## Sources

- Kalman filter based trading strategy, QuantStart:
  https://www.quantstart.com/articles/Kalman-Filter-Based-Trading-Strategy/
- Kalman filter trading strategy, Robot Wealth:
  https://robotwealth.com/kalman-filter-trading-strategy/

## Files

- `indicators.py` — Kalman filter + 20-bar SMA of the filter + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_kalman_filter_trend.py` — 19 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/kalman_filter_trend -v
python3 strategies/kalman_filter_trend/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$3,306.48 on 645 trades
(combined Sharpe -1.11, MaxDD -16.9%, PF 0.87). BTC loses
most (-$2,642, PF 0.67, Sharpe -2.07); HYPE wins small
(+$278, PF 1.03). The filter/SMA cross lags the move it is
meant to catch: entries arrive after the fast part of the
move, and the price-cross exit then gives back the rest. See
BACKTEST.md.

Paper only, no live execution.
