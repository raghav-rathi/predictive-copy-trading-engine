# carry_exit_rule_sweep (batch 80)

FAIL — stepping aside when trailing funding turns negative does
not beat staying in. Always-on $30k basket net APR 5.26% (gross
7.37%, 9bp RT, 2%/yr drag). Exit rules (daily checkpoints,
trailing-24h mean < 0 for k days, re-enter when > 0): k=1 net
4.84% (5 round trips, 96.5% time in market, $162 costs); k=3
net 5.23% (1 round trip, 98.6% in); k=7 net 5.26% (never
triggered — identical to always-on). The rules do dodge some
negative funding (gross APR rises to 7.45%/7.43% for k=1/k=3),
but the dodged amount is tiny because trailing-24h basket
funding is almost never negative in this climate, and k=1's
whipsaw costs ($135 extra vs always-on) swamp its $18 funding
saved. Best edge +0.00pp vs the >0.25pp gate.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_exit_rule_sweep/run_carry_exit_rule_sweep.py
python3 -m unittest discover -s strategies/carry_exit_rule_sweep -t .
```

Paper only, no network in tests or runner (local CSVs).
