# Williams Accumulation/Distribution

Larry Williams' WAD (TA-Lib `wad`). It is a PRICE-ONLY
indicator — no volume enters the calculation anywhere. WAD
asks how much of each bar's range the close managed to keep,
and accumulates it:

- TRH = max(prev close, high); TRL = min(prev close, low).
- If close > prev close: add (close - TRL).
- If close < prev close: add (close - TRH).
- If close == prev close: add 0.
- WAD is the cumulative sum (first bar: 0).

The trading signal is the oscillator form: WAD minus its
13-bar SMA. In a steady trend WAD runs ahead of its own
average (oscillator > 0 in an uptrend, < 0 in a downtrend);
the oscillator crossing zero marks the turn.

## Rules

- **Long entry:** oscillator crosses above 0 AND close is
  above EMA(20).
- **Short entry:** oscillator crosses below 0 AND close is
  below EMA(20).
- **Long exit:** oscillator crosses below 0.
- **Short exit:** oscillator crosses above 0.
- The EMA(20) filter keeps the strategy from buying a zero
  cross that happens while price is still under its
  medium-term average (and the mirror for shorts). Exits are
  pure oscillator crosses — no EMA condition — so a position
  closes as soon as the accumulation regime flips.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars (EMA(20) needs 20 bars, plus margin).

All computation is causal: every value on bar i uses data
through bar i only.

## Sources

- Williams Accumulation/Distribution (TA-Lib):
  https://ta-lib.org/functions/wad.html

## Files

- `indicators.py` — TRH/TRL, WAD increments, WAD, oscillator, EMA(20), ATR(14)
- `signals.py` — oscillator-cross entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_williams_accumulation_distribution.py` — unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/williams_accumulation_distribution -v
python3 strategies/williams_accumulation_distribution/run_backtest.py
```

## Verdict

BIG LOSER on the shipped window: -$16,145.24 on 2,204 trades
(combined Sharpe -5.22, MaxDD -54.9%, PF 0.68, win rate
23.4%). The WAD oscillator whipsaws across zero on 1h
crypto — 1,568 of 2,204 trades end on the signal exit — and
the EMA(20) filter does not save it. The worst of the batch
by a wide margin. See BACKTEST.md.

Paper only, no live execution.
