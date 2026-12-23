# forward_paper_v16 (batch 74)

Harness PASS; OOS day 16: 144 bars, 0 closes, 0 open;
cumulative 13 trades net -$765.78 PF 0.28.
v15 seed untouched (md5 verified), idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v16/run_forward_paper_v16.py
python3 -m unittest discover -s strategies/forward_paper_v16 -t .
```

Paper only, no network in tests or runner (local CSVs).
