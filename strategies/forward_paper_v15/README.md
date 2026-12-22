# forward_paper_v15 (batch 73)

Harness PASS; OOS day 15: 144 bars, 0 closes, 0 open;
cumulative 13 trades net -$765.78 PF 0.28.
v14 seed untouched (md5 verified), idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v15/run_forward_paper_v15.py
python3 -m unittest discover -s strategies/forward_paper_v15 -t .
```

Paper only, no network in tests or runner (local CSVs).
