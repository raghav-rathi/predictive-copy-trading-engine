# forward_paper_v22 (batch 80)

Harness PASS; OOS day 22: 144 bars, 0 closes, 0 open;
cumulative unchanged at 20 trades net -$1,551.43 PF 0.16
win 10.0%. v21 seed untouched, idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v22/run_forward_paper_v22.py --as-of 2026-12-28
python3 -m unittest discover -s strategies/forward_paper_v22 -t .
```

Paper only, no network in tests or runner (local CSVs).
