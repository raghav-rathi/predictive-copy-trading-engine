# winner_jarque_bera_normality (batch 77)

FAIL — Jarque-Bera p-value 6.8e-179 (JB 820.48; gate p > 0.05):
per-trade net PnL is decisively non-normal. Skew +1.979,
excess kurtosis 6.200, mean $25.76, sd $176.16. The tail is
all on the upside: Hill alpha 3.70 for gains vs 17.81 for
losses (losses are stop-bounded, near-exponential-or-thinner),
and 17 trades beyond +2 sigma contribute 100.8% of net PnL
while zero trades fall below -2 sigma. Gaussian risk math
does not describe this book; it is a lottery-ticket payoff
profile, not a bell curve.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_jarque_bera_normality/run_winner_jarque_bera_normality.py
python3 -m unittest discover -s strategies/winner_jarque_bera_normality -t .
```

Paper only, no network in tests or runner (local CSVs).
