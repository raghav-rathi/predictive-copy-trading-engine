# forward_paper_v19 (batch 77)

Harness PASS; OOS day 19: 144 bars, 0 closes (silent), 0 open;
cumulative 16 trades net -$1,180.22 PF 0.20. v18 seed untouched,
idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v19/run_forward_paper_v19.py --as-of 2026-12-25
python3 -m unittest discover -s strategies/forward_paper_v19 -t .
```

Paper only, no network in tests or runner (local CSVs).
