# forward_paper_v12 (batch 70)

Harness PASS; OOS day 12: 144 bars, 1 close (hammer HYPE short
stopped out, net -$62.50 — trade #10), 0 open; cumulative 10
trades net -$425.61 PF 0.41. v11 seed untouched (md5 verified),
idempotent rerun verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v12/run_forward_paper_v12.py
python3 -m unittest discover -s strategies/forward_paper_v12 -t .
```

Paper only, no network in tests or runner (local CSVs).
