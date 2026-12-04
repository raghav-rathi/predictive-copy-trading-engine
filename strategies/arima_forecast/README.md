# ARIMA(5,1,0) Forecast Direction

Box-Jenkins ARIMA(5,1,0): an AR(5) on log returns, fit by
numpy OLS (no statsmodels dependency), rolling 500-bar window
refit every 24 bars, 1-step-ahead forecast of the next log
return. The forecast is a directional filter, not a price
predictor.

## Honest caveat

ARIMA forecasts mostly track the last value (the tildalice
finding: short-horizon ARIMA forecasts hug the most recent
observation). A raw ARIMA forecast is a weak signal on its
own, which is why this spec pairs it with an EMA(50) trend
confirmation and a +/-0.0005 dead-band: the forecast must be
clearly positive/negative *and* price must already be on the
right side of the trend before a trade fires.

## Rules

- **Model:** `r_t = c + phi1*r_{t-1} + ... + phi5*r_{t-5} + eps`,
  OLS on log returns, rolling window 500 bars, refit every 24
  bars. Forecast on bar i predicts `r_{i+1}` from returns
  through bar i (causal).
- **Long entry:** forecast > +0.0005 AND close above EMA(50).
- **Short entry:** forecast < -0.0005 AND close below EMA(50).
- **Long exit:** forecast changes sign (forecast < 0) OR close
  below EMA(50).
- **Short exit:** forecast changes sign (forecast > 0) OR close
  above EMA(50).
- Entries are level-based (re-checked every bar; the harness
  holds one position at a time).
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 550 bars (500-bar fit window + margin).

All computation is causal: every value on bar i uses closes
through bar i only. Refits are vectorized OLS; forecasts
between refits are one matrix multiply per 24-bar segment.

## Sources

- Time-series stock forecasting (tildalice):
  https://tildalice.io/time-series-stock-forecasting/
- ARIMA (Prandev):
  https://www.prandev.com/ARIMA.pdf

## Files

- `indicators.py` — OLS AR(5) fit + rolling 1-step forecast / EMA(50)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_arima_forecast.py` — 17 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/arima_forecast -v
python3 strategies/arima_forecast/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$14,507.66 on 2,025 trades
(combined Sharpe -7.03, MaxDD -49.8%, PF 0.61). All three
coins lose heavily; the forecast flips sign constantly, so
1,743 of 2,025 trades end on the signal exit at a small loss.
The tildalice caveat is confirmed empirically — the forecast
carries no usable directional edge on 1h crypto returns. See
BACKTEST.md.

Paper only, no live execution.
