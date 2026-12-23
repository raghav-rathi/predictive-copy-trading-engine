# winner_coin_side_matrix (batch 74)

PASS — 5 of 6 coin x side cells net-positive (gate >= 4), worst
cell BTC/long -$142.93 = 1.5% of pooled net (gate <= 25%).
Matrix (haircut): BTC/long n=70 -$142.93 PF 0.96, BTC/short
n=47 +$1,788.54 PF 1.83; ETH/long n=74 +$4,263.45 PF 2.21,
ETH/short n=47 +$1,806.30 PF 1.76; HYPE/long n=74 +$624.96
PF 1.15, HYPE/short n=49 +$1,414.84 PF 1.66. Broad, but
ETH/long alone is ~44% of pooled net and shorts beat longs on
expectancy ($35.03 vs $21.77).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_coin_side_matrix/run_winner_coin_side_matrix.py
python3 -m unittest discover -s strategies/winner_coin_side_matrix -t .
```

Paper only, no network in tests or runner (local CSVs).
Diagnostic on the same pooled trades — never double-counted.
