# Know Sure Thing (KST) Oscillator

A Know Sure Thing oscillator system (Martin Pring): KST is the
weighted sum of four rates of change — ROC(10)*1 + ROC(15)*2 +
ROC(20)*3 + ROC(30)*4 — and the signal line is a 9-period SMA of
KST. A cross of KST above its signal while KST is still below zero
is a momentum turn from oversold; the mirror is a short. The trade
exits on the opposite cross.

## Rules

- **KST:** 1*ROC(10) + 2*ROC(15) + 3*ROC(20) + 4*ROC(30), where
  ROC(n) = 100 * (close / close[n bars ago] - 1).
- **Signal line:** 9-period SMA of KST.
- **Long entry:** KST crosses above its signal line AND KST < 0.
- **Short entry:** KST crosses below its signal line AND KST > 0.
- **Long exit:** KST crosses below its signal line (no zero
  condition).
- **Short exit:** KST crosses above its signal line (no zero
  condition).
- Entries are edge-based (the crossing bar only) with the zero-side
  condition; exits are the bare opposite cross.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 50 bars (KST needs 30 bars, the signal SMA 9 more; 50
  gives margin).

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- Martin Pring, Know Sure Thing:
  https://school.stockcharts.com/doku.php?id=technical_indicators:know_sure_thing_kst

## Files

- `indicators.py` — KST, 9-period signal SMA + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_kst_oscillator.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m pytest strategies/kst_oscillator/test_kst_oscillator.py -q
python3 strategies/kst_oscillator/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$12,969.93 on 1,732 trades
(combined Sharpe -3.99, MaxDD -45.8%, PF 0.73). BTC (-$7,319) and
ETH (-$5,359) lose heavily while HYPE is near scratch (-$292);
win rates sit in the high 20s and the KST/signal cross whipsaws
constantly on 1h crypto, churning through $10,294 in fees. See
BACKTEST.md.

Paper only, no live execution.
