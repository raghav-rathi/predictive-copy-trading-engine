# Z-Score Mean Reversion

Plain statistical z-score mean reversion: z = (close - SMA(20)) /
rolling sample std(20). When price stretches beyond +/-2 sigma
from its 20-bar mean, the strategy bets on reversion to the mean
(z = 0). No Bollinger-band framing, no extra filter — the z-score
itself is the whole signal.

## Rules

- **z-score:** (close - SMA(20)) / sample std(20) of close.
  NaN until 20 bars; NaN when std is 0 (flat prices).
- **Long entry:** z < -2.0 (level-based: every bar beyond -2).
- **Short entry:** z > +2.0 (level-based).
- **Long exit:** z >= 0.
- **Short exit:** z <= 0.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 40 bars.

## Difference vs the other z-score strategies

- `strategies/zscore_reversion` enters on the CROSS of z through
  +/-2 and exits on the CROSS of z through 0, and fills a zero-std
  z-score with 0.0 (which can fire exits on flat bars). This
  strategy uses level-based entries/exits and keeps zero-std
  z-scores as NaN, so flat prices fire nothing.
- `strategies/mean_reversion_zscore` enters only on the cross BACK
  through +/-2 and only when the SMA(50) slope agrees. This
  strategy has no regime filter and enters on any bar beyond +/-2.
- The +/-2 levels are exactly the Bollinger band edges, so the
  economics are close to `strategies/bollinger_reversion` — but
  the entry/exit timing differs (level vs band tag, exit at the
  mean vs exit at the middle band).

All computation is causal: every z value on bar i uses closes
through bar i only.

## Sources

- Z-score mean reversion (statistical, +/-2 sigma):
  https://quantstock.org/strategy-guide/zscore

## Files

- `indicators.py` — z-score(20) + ATR(14)
- `signals.py` — level-based entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_zscore_mean_reversion.py` — 26 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/zscore_mean_reversion/test_zscore_mean_reversion.py -q
python3 strategies/zscore_mean_reversion/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$16,988.80 on 1,155 trades
(combined Sharpe -6.00, MaxDD -57.5%). Same story as the
Bollinger version: in a downtrending window, buying a -2 sigma
stretch is catching a falling knife — 662 of 1,155 trades end
on the harness stop rather than the signal exit. See BACKTEST.md.

Paper only, no live execution.
