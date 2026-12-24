# winner_omega_ratio (batch 75)

PASS — pooled haircut Omega($5) 1.391 (gate >= 1.15) and
Omega($20) 1.098 (gate >= 0.85); Omega(0)=1.511 is the PF.
Even at a ~20bp/trade hurdle the distribution's upside mass
exceeds its downside mass. Per underlying: dow Omega5 1.370 /
Omega20 1.074; hammer 1.431 / 1.142. Gain-to-pain 0.511.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_omega_ratio/run_winner_omega_ratio.py
python3 -m unittest discover -s strategies/winner_omega_ratio -t .
```

Paper only, no network in tests or runner (local CSVs).
