# Triple Exponential Moving Average (TEMA)

A Triple Exponential Moving Average system (Patrick Mulloy):
TEMA(21) crossing TEMA(50) is the trigger, with TEMA(100) as the
trend filter. TEMA = 3*EMA - 3*EMA(EMA) + EMA(EMA(EMA)) reacts
faster than a plain EMA of the same length, so the cross fires
earlier — at the cost of more whipsaws.

## Rules

- **TEMAs:** TEMA(21) fast, TEMA(50) slow, TEMA(100) trend, built
  on `strategies/base.py` ema (adjust=False, min_periods=n).
- **Long entry:** TEMA(21) crosses above TEMA(50) AND close >
  TEMA(100).
- **Short entry:** TEMA(21) crosses below TEMA(50) AND close <
  TEMA(100).
- **Long exit:** TEMA(21) crosses below TEMA(50) (no filter).
- **Short exit:** TEMA(21) crosses above TEMA(50) (no filter).
- A cross against the trend is ignored entirely.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 320 bars: nested EMAs compound — each EMA level needs n
  valid inputs, so TEMA(n) is first valid at bar 3n-3 (TEMA(100)
  at bar 297); 320 gives margin.

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- Patrick Mulloy, Triple Exponential Moving Average:
  https://www.investopedia.com/terms/t/triple-exponential-moving-average.asp

## Files

- `indicators.py` — TEMA(21) / TEMA(50) / TEMA(100) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_triple_ema.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/triple_ema/test_triple_ema.py -q
python3 strategies/triple_ema/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$1,706.06 on 500 trades
(combined Sharpe -0.51, MaxDD -14.6%, PF 0.93). Closest to scratch
in batch 54: HYPE wins (+$1,533.34, PF 1.22, Sharpe 1.11) while
BTC (-$2,122) and ETH (-$1,117) lose, so the combined result is a
small loss with the coins disagreeing in sign — no edge
demonstrated. See BACKTEST.md.

Paper only, no live execution.
