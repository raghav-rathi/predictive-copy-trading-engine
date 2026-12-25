# forward_paper_v18 (batch 76)

Harness PASS; OOS day 18: 144 bars, 1 close (dow HYPE short
closed, -$102.67 on the day), 0 open; cumulative 16 trades net
-$1,180.22 PF 0.20. v17 seed untouched (md5 verified),
idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v18/run_forward_paper_v18.py --as-of 2026-12-24
python3 -m unittest discover -s strategies/forward_paper_v18 -t .
```

Paper only, no network in tests or runner (local CSVs).
