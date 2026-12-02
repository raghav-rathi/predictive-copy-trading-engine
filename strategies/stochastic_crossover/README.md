# Slow Stochastic Crossover

George Lane's slow stochastic: %K(14) smoothed twice (SMA(3) then
SMA(3)) to slow %K and %D. The strategy trades the crossover of
the two lines, but only when the cross happens in extreme
territory — a bullish cross out of oversold, a bearish cross out
of overbought.

## Rules

- **Indicators:** fast %K(14) = 100 * (close - lowest low 14) /
  (highest high 14 - lowest low 14); slow %K = SMA(3) of fast %K;
  %D = SMA(3) of slow %K. ATR(14) feeds the risk layer.
- **Long entry:** slow %K crosses above %D while slow %K < 20.
- **Short entry:** slow %K crosses below %D while slow %K > 80.
- **Long exit:** slow %K crosses below %D.
- **Short exit:** slow %K crosses above %D.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars. Flat-range bars (HH == LL) give NaN %K and no signal.

All computation is causal: every value on bar i uses data through
bar i's close only.

## Sources

- George Lane Slow Stochastic (StockCharts Stochastic Oscillator):
  https://stockcharts.com/school/doku.php?id=chart_school:technical_indicators:stochastic_oscillator

## Files

- `indicators.py` — fast/slow %K, %D, ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_stochastic_crossover.py` — 29 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/stochastic_crossover/test_stochastic_crossover.py -q
python3 strategies/stochastic_crossover/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$10,988.19 on 1,058 trades
(combined Sharpe -4.62, MaxDD -37.6%). Only 30.3% of trades win
and the profit factor is 0.63 — the extreme-territory filter does
not save the crossover on 1h crypto: by the time %K crosses back
across %D, the move is mostly over. See BACKTEST.md.

Paper only, no live execution.
