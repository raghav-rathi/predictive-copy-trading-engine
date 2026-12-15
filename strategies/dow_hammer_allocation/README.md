# dow_hammer_allocation (batch 66)

Capital split between the registry winners: fixed dow/hammer
grid 25/75..0/100 + in-sample inverse-vol, linear PnL scaling,
exit-order maxDD on $60k (haircut 9bp primary; pooled 354
trades +$10,555.77 PF 1.60).

Verdict: **FAIL** — 25/75 lifts net/maxDD 16.0% (5.95 vs 5.13)
but cuts net 15.9%, past the 10% gate limit; dow tilts raise
net at a worse drawdown rate; inverse-vol (dow_w=0.551,
in-sample) does not beat 50/50 on net/maxDD. 50/50 stands.
See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/dow_hammer_allocation/run_dow_hammer_allocation.py
python3 -m unittest discover -s strategies/dow_hammer_allocation -t .
```

Paper only, no network in tests or runner (local candle CSVs).
