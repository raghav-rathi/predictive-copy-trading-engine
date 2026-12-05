# Price Momentum Oscillator

Price Momentum Oscillator (Carl Swenlin, DecisionPoint): a
double-smoothed rate-of-change oscillator. The 1-bar ROC is
smoothed twice with Swenlin's custom EMA — smoothing constant
2/period instead of the usual 2/(period+1), which makes the
smoothing slightly faster than a span EMA of the same period
— and the result is crossed against a standard 10-period EMA
signal line.

## Rules

- **ROC:** 100 × (close / close[1] − 1).
- **First smoothing:** customEMA(roc, 35), alpha = 2/35,
  seeded from its first input value.
- **PMO:** customEMA(10 × smooth1, 20), alpha = 2/20.
- **Signal:** standard span EMA(PMO, 10).
- **Long entry:** PMO crosses above its signal (edge-based).
- **Short entry:** PMO crosses below its signal.
- **Long exit:** PMO crosses below its signal (same bar as a
  short entry).
- **Short exit:** PMO crosses above its signal (same bar as a
  long entry).
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 150 bars (custom-EMA(35,20) + signal EMA(10) + margin).

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- Price Momentum Oscillator (Wickra / DecisionPoint):
  https://docs.wickra.org/Indicators/Indicator-Pmo
- Carl Swenlin, DecisionPoint (PMO originator).

## Files

- `indicators.py` — ROC, custom EMA, PMO + signal line
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_pmo_price_momentum.py` — 15 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/pmo_price_momentum -v
python3 strategies/pmo_price_momentum/run_backtest.py
```

## Verdict

NEAR-BREAKEVEN on the shipped window: −$1,462.02 combined on
1,074 trades (Sharpe −0.19, MaxDD −15.9%, PF 0.97). HYPE is
strongly positive (+$3,401.93, PF 1.20) while BTC loses
−$2,874.80 (PF 0.81) and ETH −$1,989.15 (PF 0.87) — the
combined figure is a wash between a HYPE win and two major
losses, and $8,458.52 of fees on 1,074 trades is doing most of
the damage. See BACKTEST.md for the honest caveats.

Paper only, no live execution.
