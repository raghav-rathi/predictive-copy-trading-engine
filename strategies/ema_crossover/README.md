# EMA Crossover with Trend Filter

EMA(9) crossing EMA(21) is the trigger; EMA(50) is the
trend filter. A cross is only tradable when price agrees
with the slower trend: longs need the close above EMA(50),
shorts need it below. Exits are the opposite fast/slow
cross, with no filter — once a trade is on, the cross is
the whole exit thesis.

## Rules

- **EMAs:** EMA(9) fast, EMA(21) slow, EMA(50) trend
  (adjust=False, min_periods=n, as in `strategies/base.py`).
- **Long entry:** EMA(9) crosses above EMA(21) AND close >
  EMA(50).
- **Short entry:** EMA(9) crosses below EMA(21) AND close <
  EMA(50).
- **Long exit:** EMA(9) crosses below EMA(21) (no filter).
- **Short exit:** EMA(9) crosses above EMA(21) (no filter).
- A cross against the trend is ignored entirely — the plain
  `ema_cross` system (no filter) would trade it.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 60 bars (EMA(50) needs 50 bars, plus margin).

All computation is causal: every EMA value on bar i uses closes
through bar i only.

## Sources

- John J. Murphy, "Technical Analysis of the Financial Markets"
  (EMA crossover with trend filter lineage):
  https://www.primerankacademy.site/indicatorsgyan/indicator-cheatsheet

## Files

- `indicators.py` — EMA(9) / EMA(21) / EMA(50) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_ema_crossover.py` — 22 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/ema_crossover/test_ema_crossover.py -q
python3 strategies/ema_crossover/run_backtest.py
```

## Verdict

SCRATCH on the shipped window: -$185.12 on 690 trades
(combined Sharpe 0.04, MaxDD -17.0%, PF 0.99). HYPE wins
(+$1,973.89, PF 1.19, Sharpe 1.22) while BTC and ETH lose
small; the trend filter keeps the book near zero rather than
clearly losing, but no edge is demonstrated — the combined
result is a coin flip after fees. See BACKTEST.md.

Paper only, no live execution.
