# winner_bayesian_posterior (batch 77)

PASS — P(mu > 0) = 0.9875 after the forward update at prior
n0 = 50 (gate >= 0.95); posterior mean $19.06, sd $8.51.
In-sample only: mean $22.65, sd $8.67, P(mu > 0) = 0.9955.
Prior sensitivity (+forward): n0=10 P=0.9907, n0=200 P=0.9732.
Caveat: the posterior is dominated by 364 selected in-sample
trades against 16 forward trades, so this largely restates
the in-sample record rather than validating it.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_bayesian_posterior/run_winner_bayesian_posterior.py
python3 -m unittest discover -s strategies/winner_bayesian_posterior -t .
```

Paper only, no network in tests or runner (local CSVs).
