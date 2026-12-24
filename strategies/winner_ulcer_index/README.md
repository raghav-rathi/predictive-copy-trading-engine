# winner_ulcer_index (batch 75)

PASS — pooled haircut Ulcer 1.115% (gate <= 2.0%) and Martin
18.86 (gate >= 2.0), pain index 0.789%, maxDD 3.153% on the
daily curve, underwater 79.7% of 281 days. The Martin number
is flattered by annualising a 21.0% return over ~281 days;
the Ulcer itself is the honest part: shallow but long pain.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_ulcer_index/run_winner_ulcer_index.py
python3 -m unittest discover -s strategies/winner_ulcer_index -t .
```

Paper only, no network in tests or runner (local CSVs).
