# True Strength Index

True Strength Index (William Blau, 1991): a doubly-smoothed
momentum oscillator. The raw momentum m = close − close[1]
is double-EMA-smoothed in both numerator and denominator, so
TSI measures the smoothed direction of price change relative
to the smoothed magnitude of price change — a momentum
oscillator that stays quiet in chop and only moves when
sustained moves dominate.

## Rules

- **Momentum:** m = close − close[1].
- **TSI:** 100 × EMA(EMA(m, 25), 13) / EMA(EMA(|m|, 25), 13),
  standard span EMAs. A zero denominator (flat series) yields
  TSI = 0.
- **Signal:** EMA(TSI, 7).
- **Long entry:** TSI crosses above its signal AND TSI > 0
  (edge-based, only crosses agreeing with the zero-line side).
- **Short entry:** TSI crosses below its signal AND TSI < 0.
- **Long exit:** TSI crosses below its signal OR TSI crosses
  below 0.
- **Short exit:** TSI crosses above its signal OR TSI crosses
  above 0.
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 100 bars (double EMA(25,13) + signal EMA(7) + margin).

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- True Strength Index (Wikipedia):
  https://en.wikipedia.org/wiki/True_strength_index
- William Blau, "Momentum, Direction, and Divergence" (1991).

## Files

- `indicators.py` — double-smoothed TSI + signal line
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_tsi_true_strength.py` — 13 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/tsi_true_strength -v
python3 strategies/tsi_true_strength/run_backtest.py
```

## Verdict

NET NEGATIVE on the shipped window: −$4,382.92 combined on 611
trades (Sharpe −1.43, MaxDD −22.2%, PF 0.80). All three coins
lose (BTC −$1,681.07, ETH −$429.58, HYPE −$2,272.27) and the
short leg is the worst of it (−$3,566.73 vs longs −$816.20).
The TSI/signal cross fires constantly on 1h crypto and the
zero-line filter does not save it — see BACKTEST.md for the
honest caveats.

Paper only, no live execution.
