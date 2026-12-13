# carry_rebalance_sweep (batch 64)

Rebalance/rotation frequency sweep for the always-on funding
carry book: never-rotate equal-weight BTC/ETH/HYPE basket vs
monthly (720h) / weekly (168h) / daily (24h) rotation of the
whole book into the highest trailing-7d funding coin, each
rotation charged 11bp RT on rotated notional. Funding window
t in [1773525600000, 1797170400000); spot drag 0/2/5% APR as
carry_deployment; batch-62 baseline replicated first (5.18%).

Verdict: **PASS** — monthly rotation nets 5.94% APR at 2% drag,
+0.77pp over never-rotate (5.17%), clearing the >+0.5pp gate.
Weekly (3.87%, -1.30pp) and daily (2.33%, -2.85pp) rotation are
churn: gross funding rises but rotation costs eat more. See
CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/carry_rebalance_sweep/run_carry_rebalance_sweep.py
HOME=/tmp/empty python3 -m unittest discover -s strategies/carry_rebalance_sweep -t .
```

Paper only, no network (local funding CSVs).
