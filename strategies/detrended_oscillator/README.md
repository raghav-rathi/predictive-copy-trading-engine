# Detrended Price Oscillator (DPO)

DPO = close − SMA(20) shifted back 11 bars (20/2 + 1). The shift
centres the moving average on the current bar, removing the
trend component so the oscillator measures the pure price
cycle: DPO above 0 means price sits above its own centred
trend, below 0 it has turned down.

## Rules

- **DPO:** close − SMA(20) shifted back 11 bars.
- **Long entry:** DPO crosses above 0.
- **Short entry:** DPO crosses below 0.
- **Long exit:** DPO crosses below 0 (the opposite zero cross).
- **Short exit:** DPO crosses above 0 (the opposite zero cross).
- A trade is held exactly while DPO stays on its side of zero.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 40 bars (SMA(20) needs 20 bars, shifted 11 → DPO valid
  from bar 30, plus margin).

All computation is causal: every DPO value on bar i uses closes
through bar i only.

## Sources

- Detrended Price Oscillator (StockCharts):
  https://school.stockcharts.com/doku.php?id=technical_indicators:detrended_price_oscillator
- Detrended Price Oscillator (Investopedia):
  https://www.investopedia.com/terms/d/detrended-price-oscillator-dpo.asp

## Files

- `indicators.py` — SMA(20) shifted 11 + DPO + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_detrended_oscillator.py` — 20 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/detrended_oscillator -v
python3 strategies/detrended_oscillator/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$8,758.10 on 1,430 trades
(combined Sharpe -2.31, MaxDD -34.3%, PF 0.81). All three coins
lose; BTC is worst (-$4,903.75, Sharpe -3.33, MaxDD -50.7%)
and the win rate is only 24.1%. The zero cross fires far too
often in chop — 1,430 trades, the most in this batch — and
each whipsaw pays fees while the 2xATR stop caps the upside
of the real moves. No edge is demonstrated. See BACKTEST.md.

Paper only, no live execution.
