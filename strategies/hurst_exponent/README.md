# Hurst Exponent Regime Filter

A rolling 100-bar Hurst exponent (rescaled-range analysis on
log returns) classifies the market: H > 0.55 is a trending
regime, H < 0.45 is a mean-reverting regime, and the band in
between is a dead zone with no entries. The trigger is an
EMA(12)/EMA(26) cross — traded in its own direction in the
trend regime, faded in the mean-reversion regime.

## Rules

- **Hurst:** R/S estimate over 100 log returns: demean the
  returns, R = range of the cumulative deviations, S = sample
  std of the returns, H = log(R/S) / log(50). First valid
  value at bar 100.
- **Regimes:** trend H > 0.55; mean-reversion H < 0.45; dead
  zone 0.45 <= H <= 0.55 (no entries).
- **Trend long:** EMA(12) crosses above EMA(26). **Trend
  short:** EMA(12) crosses below EMA(26).
- **Mean-reversion long:** EMA(12) crosses *below* EMA(26)
  (fade). **Mean-reversion short:** EMA(12) crosses *above*
  EMA(26) (fade).
- **Exits:** the cross opposite to the one that entered the
  trade, in the same regime. A trend long exits on cross
  down; a mean-reversion long exits on cross up. If the
  regime drifts into the dead zone while a trade is open, no
  signal exit fires and the harness stop / trail / max-hold
  closes the trade.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 120 bars (Hurst needs 101 closes, plus margin).

Known caveat, disclosed not tuned away: the R/S estimator is
upward-biased in small samples — a pure random walk reads
~0.62 median at n=100 — so the trend regime fires more often
than the mean-reversion regime on noise. The thresholds were
fixed a priori anyway.

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- Hurst exponent / rescaled range analysis, Investopedia:
  https://www.investopedia.com/terms/h/hurstexponent.asp

## Files

- `indicators.py` — Hurst exponent + regimes + EMA(12)/EMA(26) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_hurst_exponent.py` — 20 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/hurst_exponent -v
python3 strategies/hurst_exponent/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$3,194.99 on 570 trades
(combined Sharpe -0.97, MaxDD -15.8%, PF 0.87). BTC loses
most (-$2,462, PF 0.70, Sharpe -1.84); HYPE wins small
(+$316, PF 1.04). The regime filter does not save the EMA
cross: 491 of 570 trades end on the harness stop/trail and
only 79 on the opposite cross. See BACKTEST.md.

Paper only, no live execution.
