# Moving Average Ribbon

Eight EMAs (10, 15, 20, 25, 30, 35, 40, 45). In an uptrend
the ribbon fans out with the fastest EMA on top; in a
downtrend it inverts with the fastest at the bottom; in a
range the lines tangle and cross each other. A trade is taken
only when the whole ribbon agrees: fully ordered ascending
with price above the fastest EMA for longs, fully descending
with price below it for shorts. Exits watch just the two
fastest lines — they are the first to tangle when a trend
turns, so waiting for the whole ribbon to invert would give
the move back.

## Rules

- **Ribbon:** EMAs 10, 15, 20, 25, 30, 35, 40, 45
  (adjust=False, min_periods=n, as in `strategies/base.py`).
- **Long entry:** ribbon fully ordered ascending (fastest on
  top) AND close above the fastest EMA, on the first bar the
  regime appears.
- **Short entry:** ribbon fully ordered descending AND close
  below the fastest EMA, on the first bar the regime appears.
- **Long exit:** fastest EMA crosses below the second-fastest.
- **Short exit:** fastest EMA crosses above the second-fastest.
- Entries are edge-based: one entry per ordered regime, not
  one per bar while the ribbon stays ordered.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 55 bars (EMA(45) needs 45 bars, plus margin).

All computation is causal: every EMA value on bar i uses closes
through bar i only.

## Sources

- Moving Average Ribbon (Investopedia):
  https://www.investopedia.com/terms/m/moving-average-ribbon.asp

## Files

- `indicators.py` — 8 EMAs (named + rib_1..rib_8 aliases) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_ma_ribbon.py` — 21 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/ma_ribbon -v
python3 strategies/ma_ribbon/run_backtest.py
```

## Verdict

SCRATCH on the shipped window: +$196.69 on 600 trades
(combined Sharpe 0.14, MaxDD -16.3%, PF 1.01). HYPE wins
(+$2,105.68, PF 1.26, Sharpe 1.34) while BTC and ETH lose
about $1,000 each; the combined result is a coin flip after
fees and the coins disagree in sign, so no edge is
demonstrated — this is the best result in the batch only
because the other three lose. See BACKTEST.md.

Paper only, no live execution.
