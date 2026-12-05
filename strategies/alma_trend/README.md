# Arnaud Legoux Moving Average Trend

ALMA(9, offset 0.85, sigma 6) after Legoux & Kouzis-Loukas (2009):
a Gaussian-weighted moving average whose window is centred near
the newest bars, so it tracks price closely with little lag while
still smoothing. Trend is read off the ALMA itself — price above
a rising ALMA is long, price below a falling ALMA is short.

## Rules

- **ALMA(9, 0.85, 6):** m = floor(0.85·8) = 6, s = 9/6 = 1.5,
  w[i] = exp(−(i−m)²/(2s²)) for i = 0..8 with i = 0 the oldest
  bar; ALMA = Σw[i]·close[t−8+i] / Σw[i].
- **Long entry:** close above ALMA AND ALMA rising (ALMA > ALMA[1]),
  first bar both hold (edge-based).
- **Short entry:** close below ALMA AND ALMA falling, first bar only.
- **Long exit:** ALMA stops rising (ALMA ≤ ALMA[1]).
- **Short exit:** ALMA stops falling (ALMA ≥ ALMA[1]).
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 60 bars (ALMA valid from bar 8; margin for the ATR).

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- Arnaud Legoux Moving Average (TA-Lib):
  https://ta-lib.org/functions/alma.html
- Legoux & Kouzis-Loukas (2009), "The Arnaud Legoux Moving
  Average".

## Files

- `indicators.py` — ALMA weights + ALMA(9) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_alma_trend.py` — 19 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/alma_trend -v
python3 strategies/alma_trend/run_backtest.py
```

## Verdict

CLEAR LOSER: −$19,686.72 combined on 3,066 trades (Sharpe
−5.49, MaxDD −66.4%, PF 0.69) — the worst net result in batch
56. ALMA's Gaussian window centres near the newest bars, so
its slope flips even more readily than HMA's. See BACKTEST.md
for the honest numbers.

Paper only, no live execution.
