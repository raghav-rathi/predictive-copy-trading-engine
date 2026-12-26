# winner_sprt_forward (batch 77)

PASS (inconclusive) — forward LLR = -1.1477 vs boundaries
A = +2.9444 / B = -2.9444 (alpha = beta = 0.05): SPRT decision
is "continue", evidence not yet decisive against H1
(expectancy = in-sample mu $25.76). But vindication is far:
384 further trades earning exactly mu would be needed to cross
A, and cum at n=30 would have to reach +$3,943.15 to accept H1
or fall to -$3,170.30 to accept H0. Passing this gate means
"not falsified yet", nothing more.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_sprt_forward/run_winner_sprt_forward.py
python3 -m unittest discover -s strategies/winner_sprt_forward -t .
```

Paper only, no network in tests or runner (local CSVs).
