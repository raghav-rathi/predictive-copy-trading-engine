# carry_funding_hour_of_day (batch 72)

PASS — carry income is spread almost uniformly across the
UTC day: the basket's best 4 hours (02/05/16/14Z) contribute
17.5% of net funding income (gate <=30%; uniform 16.7%),
worst 4 contribute 16.0%, slot APRs span 6.98-7.74%, and
Kruskal-Wallis across hour groups gives H = 17.0 (df 23,
p = 0.81). No hour must be staffed or specially margined.

Motivation: batch 71 showed carry income is not concentrated
in tail hours; this checks the clock axis — whether income
piles into specific UTC hours (e.g. US session) that a
holder would need to be awake/liquid for.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_hour_of_day/run_carry_funding_hour_of_day.py
python3 -m unittest discover -s strategies/carry_funding_hour_of_day -t .
```

Paper only, no network in tests or runner (local CSVs).
