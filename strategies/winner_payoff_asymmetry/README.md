# winner_payoff_asymmetry (batch 69)

PASS — payoff 2.09 (gate >=1.8), win rate 42.9% vs breakeven 32.4% (margin 10.5pp, gate >=5pp), binary Kelly 0.155. Both underlyings similar (dow 2.04, hammer 2.19); Kelly is an upper bound, not sizing advice.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_payoff_asymmetry/run_winner_payoff_asymmetry.py
python3 -m unittest discover -s strategies/winner_payoff_asymmetry -t .
```

Paper only, no network in tests or runner (local CSVs).
