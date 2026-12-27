# winner_kelly_fraction_audit (batch 78)

PASS — binary Kelly f* = 0.1379 (p 41.9%, b 2.065) sits in
(0, 0.25] and empirical growth at half the growth-optimal
f = 0.11 is positive (g(0.055) = 0.009700/trade, 78% of max
growth). Binary and empirical Kelly roughly agree; both are
in-sample upper bounds on a selected book that forward paper
contradicts — not a sizing recommendation.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_kelly_fraction_audit/run_winner_kelly_fraction_audit.py
python3 -m unittest discover -s strategies/winner_kelly_fraction_audit -t .
```

Paper only, no network in tests or runner (local CSVs).
