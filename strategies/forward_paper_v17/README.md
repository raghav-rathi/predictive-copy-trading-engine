# forward_paper_v17 (batch 75)

Harness PASS; OOS day 17: 144 bars, 2 closes, 1 open
(dow HYPE short, MTM -$49.28); cumulative 15 trades net
-$1,077.55 PF 0.22. v16 seed untouched (md5 verified),
idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v17/run_forward_paper_v17.py
python3 -m unittest discover -s strategies/forward_paper_v17 -t .
```

Paper only, no network in tests or runner (local CSVs).
