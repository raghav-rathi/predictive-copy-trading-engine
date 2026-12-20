# forward_paper_v13 (batch 71)

Harness PASS; OOS day 13: 144 bars, 0 closes, 0 open; cumulative
10 trades net -$425.61 PF 0.41. v12 seed untouched (md5
verified), idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v13/run_forward_paper_v13.py
python3 -m unittest discover -s strategies/forward_paper_v13 -t .
```

Paper only, no network in tests or runner (local CSVs).
