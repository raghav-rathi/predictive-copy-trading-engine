# forward_paper_v21 (batch 79)

Harness PASS; OOS day 21: 144 bars, 3 closes (dow BTC/ETH/
HYPE longs, all stops, net -$97.97/-$81.20/-$98.82), 0 open;
cumulative 20 trades net -$1,551.43 PF 0.16 win 10.0%.
v20 seed untouched, idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v21/run_forward_paper_v21.py --as-of 2026-12-27
python3 -m unittest discover -s strategies/forward_paper_v21 -t .
```

Paper only, no network in tests or runner (local CSVs).
