# Vortex Indicator (Confirmed Cross)

The Vortex Indicator (Botes & Siepman, TASC Jan 2010) measures
whether buying or selling pressure dominates a 14-bar window:
VI+ = rolling 14-sum of |high - prior low| / rolling 14-sum of
true range, VI- the mirror. The classic trigger is the VI+/VI-
cross — but this strategy only trades a cross when the crossing
line is itself rising vs the prior bar, filtering out crosses
caused by the opposing line collapsing rather than the new leader
strengthening.

## Rules

- **VI+ / VI-:** 14-period Vortex Indicator, canonical construction.
- **Long entry:** VI+ crosses above VI- AND VI+ > VI+(prior bar).
- **Short entry:** VI- crosses above VI+ AND VI- > VI-(prior bar).
- **Long exit:** VI- crosses above VI+ (plain cross, no confirmation).
- **Short exit:** VI+ crosses above VI-.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars.

## Difference vs strategies/vortex

`strategies/vortex` trades the plain 14-period VI cross: every
cross is an entry, including crosses where the new leader is flat
or falling and only the opposing line dropped. This strategy adds
the rising-line confirmation to entries only; exits keep the plain
cross. On the shipped window the confirmation saves ~$874
(-$6,448 vs -$7,321 for the plain cross) and 133 trades — a small
improvement, not a new edge. See CALIBRATION.md.

All computation is causal: every VI value on bar i uses data
through bar i only.

## Sources

- Etienne Botes & Douglas Siepman, "The Vortex Indicator",
  Technical Analysis of Stocks & Commodities, Jan 2010:
  https://www.investopedia.com/terms/v/vortex-indicator-vi.asp

## Files

- `indicators.py` — Vortex Indicator(14) + ATR(14)
- `signals.py` — confirmed-cross entry / plain-cross exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_vortex_indicator.py` — 26 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/vortex_indicator/test_vortex_indicator.py -q
python3 strategies/vortex_indicator/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$6,447.69 on 1,855 trades
(combined Sharpe -1.36, MaxDD -27.5%). Win rate 30.9% and profit
factor 0.89 across all three coins — the confirmed Vortex cross
does not beat the 1h crypto trend noise; ETH and HYPE are near
breakeven but BTC drags the book down. See BACKTEST.md.

Paper only, no live execution.
