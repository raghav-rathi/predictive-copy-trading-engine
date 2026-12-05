# Session VWAP Mean Reversion

Crypto trades 24/7, so the session anchor is the UTC day: VWAP
resets at 00:00 UTC. Price stretched 2 sigma away from the
day's VWAP in a ranging market (ADX < 22) is faded back toward
VWAP; a trending market (ADX > 25) is not faded at all.

## Rules

- **Session VWAP:** cumulative Σ(typical·volume) / Σvolume
  within each UTC day, typical = (H+L+C)/3. Resets 00:00 UTC.
- **Bands:** upper = VWAP + 2.0·std20(close − VWAP), lower =
  VWAP − 2.0·std20(close − VWAP); std20 is the rolling 20-bar
  (sample) std of the close's distance from VWAP. The first bars
  of each UTC day have a tiny VWAP sample — per spec, nothing is
  smoothed across days.
- **Regime filter:** Wilder ADX(14) (shared `strategies.base`
  helper). Enter only when ADX < 22; the ADX > 25 exit also
  fires when a range breaks into a trend.
- **Long entry:** close below the lower band AND ADX < 22, first
  bar both hold (edge-based).
- **Short entry:** close above the upper band AND ADX < 22,
  first bar only.
- **Long exit:** close back to VWAP (close ≥ VWAP) OR ADX > 25.
- **Short exit:** close back to VWAP (close ≤ VWAP) OR ADX > 25.
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 100 bars (20-bar band std + ADX(14) + margin).

All computation is causal: every value on bar i uses data
through bar i only.

## Sources

- Mean Reversion Trading Against VWAP Bands in Ranging Regimes
  (Prop Ledger):
  https://prop-ledger.org/learn/paper/strategy-mean-reversion-trading-against-vwap-bands-in-ranging-regimes
- Wilder ADX(14) regime filter, as in `strategies.base.adx`.

## Files

- `indicators.py` — session VWAP + bands + ADX(14) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_vwap_mean_reversion.py` — 19 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/vwap_mean_reversion -v
python3 strategies/vwap_mean_reversion/run_backtest.py
```

## Verdict

LOSER, but the least-bad in batch 56: −$5,591.73 combined on
383 trades (Sharpe −3.54, MaxDD −19.1%, PF 0.63). A near-coin-
flip win rate (46.7%) with expectancy −$14.60/trade — fading
2-sigma daily-VWAP stretches does not revert on hourly crypto.
See BACKTEST.md for the honest numbers.

Paper only, no live execution.
