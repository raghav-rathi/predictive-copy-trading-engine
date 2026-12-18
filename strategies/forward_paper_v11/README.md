# forward_paper_v11 (batch 69)

Harness PASS; OOS day 11: 144 bars, 0 closes, 1 open (hammer HYPE short, MTM +$29.30); cumulative unchanged 9 trades net -$363.11 PF 0.45. v10 seed untouched (md5 verified), idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v11/run_forward_paper_v11.py
python3 -m unittest discover -s strategies/forward_paper_v11 -t .
```

Paper only, no network in tests or runner (local CSVs).
