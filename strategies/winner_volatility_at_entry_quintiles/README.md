# winner_volatility_at_entry_quintiles (batch 80)

PASS — top-vol quintile is only 18.8% of net and all 5 quintiles
have positive expectancy (haircut). Net is NOT concentrated in
high-vol entries; if anything the quietest quintile is the weak
one (5.0% of net, PF 1.11) and Q2/Q3 carry the book. Quintiles
are partly a coin proxy (Q5 is 55/73 HYPE, Q1 has no HYPE).
In-sample selected book; diagnostic, not new alpha.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_volatility_at_entry_quintiles/run_winner_volatility_at_entry_quintiles.py
python3 -m unittest discover -s strategies/winner_volatility_at_entry_quintiles -t .
```

Paper only, no network in tests or runner (local CSVs).
