# Williams %R

Larry Williams' %R(14): the close's position inside the last
14 bars' high-low range, scaled to -100..0. Readings above -20
are overbought, below -80 oversold. The strategy buys the turn
out of oversold and shorts the turn out of overbought, exiting
when %R reaches the opposite extreme.

## Rules

- **Indicator:** %R(14) = -100 * (highest high 14 - close) /
  (highest high 14 - lowest low 14). ATR(14) feeds the risk layer.
- **Long entry:** %R crosses above -80 (turning out of oversold).
- **Short entry:** %R crosses below -20 (turning out of overbought).
- **Long exit:** %R reaches -20 or higher (level: back to overbought).
- **Short exit:** %R reaches -80 or lower (level: back to oversold).
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars. Flat-range bars (HH == LL) give NaN %R and no signal.

All computation is causal: every value on bar i uses data through
bar i's close only.

## Sources

- Williams %R (Larry Williams, 1973):
  https://blog.ueex.com/williams-r-indicator/

## Files

- `indicators.py` — %R(14), ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_williams_r.py` — 28 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/williams_r/test_williams_r.py -q
python3 strategies/williams_r/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$16,851.96 on 1,661 trades
(combined Sharpe -5.82, MaxDD -56.5%). Win rate 45.7% looks
respectable but the profit factor is 0.68 — losers are bigger
than winners, and 893 of 1,661 trades end on the harness stop,
meaning the level-based exit usually arrives too late. See
BACKTEST.md.

Paper only, no live execution.
