# Relative Vigor Index

The Relative Vigor Index (John Ehlers) compares the
(close − open) range to the (high − low) range, each smoothed
over 10 bars. The signal line is a 4-bar weighted moving
average of the RVI. The system trades the RVI/signal cross
only while the RVI is still on the opposite side of zero —
a bullish cross while vigor is still negative, a bearish
cross while it is still positive.

## Rules

- **RVI:** SMA10(close − open) / SMA10(high − low). First
  valid value at bar 9. A zero denominator (a zero-range
  10-bar window) yields NaN, never a divide-by-zero.
- **Signal:** 4-bar weighted moving average of RVI, weights
  1, 2, 3, 4 (most recent heaviest). First valid value at
  bar 12.
- **Long entry:** RVI crosses above its signal line while
  RVI < 0.
- **Short entry:** RVI crosses below its signal line while
  RVI > 0.
- **Long exit:** RVI crosses below its signal line.
- **Short exit:** RVI crosses above its signal line.
- The level filter is the point: a cross that happens while
  RVI is already on the trade's side (e.g. crossing up while
  already positive) is a late, crowded signal and is not
  traded. Exits are the bare opposite cross.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 20 bars (RVI needs 10, signal needs 13, plus margin).

All computation is causal: every value on bar i uses OHLC
through bar i only.

## Sources

- Relative Vigor Index, StockCharts:
  https://school.stockcharts.com/doku.php?id=technical_indicators:relative_vigor_index
- Relative Vigor Index, Investopedia:
  https://www.investopedia.com/terms/r/relative-vigor-index.asp

## Files

- `indicators.py` — RVI + signal line + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_relative_vigor.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/relative_vigor -v
python3 strategies/relative_vigor/run_backtest.py
```

## Verdict

BIG LOSER on the shipped window: -$21,714.49 on 3,247
trades (combined Sharpe -9.11, MaxDD -72.8%, PF 0.58). All
three coins lose ~$7,000 each with near-identical
statistics — the RVI crosses its 4-bar signal constantly on
1h crypto, so the system trades roughly every other bar and
bleeds on fees and whipsaw. The worst strategy in batch 54
by a wide margin. See BACKTEST.md.

Paper only, no live execution.
