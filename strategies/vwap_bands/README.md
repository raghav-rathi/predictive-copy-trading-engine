# Rolling VWAP Bands

A 24-bar (24h on 1h bars) rolling VWAP from typical price and
volume, with bands at VWAP ± 1.5 standard deviations of
(close − VWAP) over the same 24 bars. The band width adapts:
in a quiet tape the deviation is small and the bands hug
VWAP; in a volatile tape they widen. This is a breakout read
of the bands, not a reversion read: a close outside the band
means price has stretched far enough from the volume-weighted
fair value that momentum, not mean-reversion, is the bet —
and the trade is held until price comes all the way back to
the VWAP line.

## Rules

- **VWAP:** 24-bar rolling Σ(typical price × volume) / Σ(volume).
- **Bands:** VWAP ± 1.5 × rolling 24-bar std of (close − VWAP).
- **Long entry:** close crosses above the upper band.
- **Short entry:** close crosses below the lower band.
- **Long exit:** close crosses back below the VWAP line.
- **Short exit:** close crosses back above the VWAP line.
- The exit is wide by design; the harness stop/trail does the
  cutting when the stretch keeps stretching.
  Max hold 120 bars.
- Warmup 60 bars (VWAP needs 24 bars; the deviation std needs
  24 valid deviations → bands valid from bar 46, plus margin).

All computation is causal: every value on bar i uses bars
through bar i only.

## Sources

- VWAP (StockCharts):
  https://school.stockcharts.com/doku.php?id=technical_indicators:vwap
- VWAP (Investopedia):
  https://www.investopedia.com/terms/v/vwap.asp

## Files

- `indicators.py` — 24-bar rolling VWAP + deviation bands + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_vwap_bands.py` — 20 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/vwap_bands -v
python3 strategies/vwap_bands/run_backtest.py
```

## Verdict

LOSER, near scratch, on the shipped window: -$1,270.21 on
843 trades (combined Sharpe -0.20, MaxDD -12.4%, PF 0.97).
ETH (+$406.40) and HYPE (+$768.02) both win small while BTC
loses -$2,444.63; the exit mix is stop-heavy (651 of 843
trades end on the stop/trail, only 192 on the return-to-VWAP
signal), so the wide VWAP exit rarely gets to close a trade.
No edge is demonstrated. See BACKTEST.md.

Paper only, no live execution.
