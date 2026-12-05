# Hull Moving Average Trend

HMA(16) after Alan Hull (2005): the Hull Moving Average cuts the
lag of a plain moving average by differencing two WMAs and
smoothing the result with a short WMA. Trend is read off the
HMA itself — price above a rising HMA is long, price below a
falling HMA is short.

## Rules

- **HMA(16)** = WMA(2·WMA(close, 8) − WMA(close, 16), 4), with
  integer-truncated derived periods (16/2 = 8, √16 = 4) exactly
  as Hull / TA-Lib specify. WMA weights run 1 (oldest) to n
  (newest).
- **Long entry:** close above HMA AND HMA rising (HMA > HMA[1]),
  first bar both hold (edge-based).
- **Short entry:** close below HMA AND HMA falling, first bar only.
- **Long exit:** HMA stops rising (HMA ≤ HMA[1]).
- **Short exit:** HMA stops falling (HMA ≥ HMA[1]).
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 60 bars (HMA valid from bar 18; margin for the ATR).

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- Hull Moving Average (TA-Lib):
  https://ta-lib.org/functions/hma.html
- Alan Hull (2005), "How to Use the Hull Moving Average".

## Files

- `indicators.py` — WMA + HMA(16) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_hma_trend.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/hma_trend -v
python3 strategies/hma_trend/run_backtest.py
```

## Verdict

CLEAR LOSER: −$18,337.05 combined on 2,570 trades (Sharpe
−5.05, MaxDD −62.5%, PF 0.70). The HMA's low lag becomes a
liability on 1h crypto — the slope flips on every wiggle, the
exit fires, and the next entry fires almost immediately. See
BACKTEST.md for the honest numbers.

Paper only, no live execution.
