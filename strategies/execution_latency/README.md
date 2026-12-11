# execution_latency (batch 62)

Measures this VM's real Hyperliquid REST latency and models what
entry delay costs against the 9bp maker-haircut budget.

- Probe (opt-in `--probe`, **offline by default**): 40 keep-alive
  POSTs of `{"type": "allMids"}` to
  `https://api.hyperliquid.xyz/info`. Result 2026-12-11T14:18Z:
  median **283.0ms**, warm median 272.8ms, p90 341.6ms,
  p99 659.6ms, min 193.7ms, max/cold-first 716.1ms, 0 failures.
- Delay-cost model (offline, cached 1h candles, Brownian
  upper-bound proxy): worst coin (HYPE) 1s delay = **0.90bp**,
  2s = 1.28bp — ~10–14% of the 9bp haircut budget.
- Gate (median RTT < 500ms AND 1s delay cost < 3bp): **PASS**.

```bash
python3 strategies/execution_latency/run_execution_latency.py          # offline
python3 strategies/execution_latency/run_execution_latency.py --probe  # network
python3 -m unittest strategies.execution_latency.test_execution_latency
```

Offline runs preserve any earlier probe block in `results.json`
and report PENDING if none exists. Measurement only — no orders,
no signing, no credentials. See CALIBRATION.md for caveats
(proxied egress, REST ≠ WS/order-entry latency).
