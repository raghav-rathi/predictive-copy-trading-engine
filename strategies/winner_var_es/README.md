# winner_var_es (batch 73)

PASS — per-trade ES95 $133.10 (gate <= $300) and daily
VaR99 $384.70 (gate <= $600 = 1% of a $60k book), loss-
positive convention. The per-trade left tail is stop-capped
(worst trade -$141.86, ES99 $138.79); daily tail is wider
(VaR95 $334.22, ES95 $375.38, ES99 $432.89, worst day
-$487.23 over 278 days) but inside budget. 99% tails rest
on ~4 trades / 3 days — noisy by construction.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_var_es/run_winner_var_es.py
python3 -m unittest discover -s strategies/winner_var_es -t .
```

Paper only, no network in tests or runner (local CSVs).
