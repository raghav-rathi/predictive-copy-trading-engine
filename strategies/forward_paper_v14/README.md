# forward_paper_v14 (batch 72)

Harness PASS; OOS day 14: 144 bars, 3 closes (all dow, all
losses), 0 open; cumulative 13 trades net -$765.78 PF 0.28.
v13 seed untouched (md5 verified), idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v14/run_forward_paper_v14.py
python3 -m unittest discover -s strategies/forward_paper_v14 -t .
```

Paper only, no network in tests or runner (local CSVs).
