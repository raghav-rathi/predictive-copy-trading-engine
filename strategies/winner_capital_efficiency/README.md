# winner_capital_efficiency (batch 70)

PASS, narrowly on both legs — net 17.47bp per $ traded notional
(gate >=15bp) on $5.79M traded (entry+exit legs), turnover
96.5x the $60k book capital (gate <=100x). Entry-leg-only the
same book is 34.95bp / 48.2x, so the verdict is definition-
sensitive; mean concurrent notional is only $6,393 (10.7% of
book) — the capital is mostly idle, the churn is not.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_capital_efficiency/run_winner_capital_efficiency.py
python3 -m unittest discover -s strategies/winner_capital_efficiency -t .
```

Paper only, no network in tests or runner (local CSVs).
