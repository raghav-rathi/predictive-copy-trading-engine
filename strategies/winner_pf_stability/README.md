# winner_pf_stability (batch 70)

PASS — PF is a stream property, not one lucky stretch: 90.0% of
30 rolling 60-trade windows PF > 1 (gate >=70%), median rolling
PF 1.39 (gate >=1.2), p10 1.11, min 0.81; all four exit-order
quarters PF > 1.27; PF ex-top-5 wins still 1.35. Windows overlap
(step 10), so this measures smoothness, not significance.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_pf_stability/run_winner_pf_stability.py
python3 -m unittest discover -s strategies/winner_pf_stability -t .
```

Paper only, no network in tests or runner (local CSVs).
