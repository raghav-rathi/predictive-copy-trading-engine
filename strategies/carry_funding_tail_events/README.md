# carry_funding_tail_events (batch 71)

PASS — carry income is not a tail lottery: the basket's
top-5% of hours contribute only 13.7% of net funding income
(gate <=50%); top-1% 4.7%, top-10% 21.2%. HYPE is the most
concentrated leg (top-5% = 20.4%).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_tail_events/run_carry_funding_tail_events.py
python3 -m unittest discover -s strategies/carry_funding_tail_events -t .
```

Paper only, no network in tests or runner (local CSVs).
