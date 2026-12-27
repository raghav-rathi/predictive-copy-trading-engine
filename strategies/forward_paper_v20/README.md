# forward_paper_v20 (batch 78)

Harness PASS; OOS day 20: 144 bars, 1 close (hammer ETH short
stop, net -$93.21), 0 open; cumulative 17 trades net
-$1,273.43 PF 0.19. v19 seed untouched, idempotent rerun
verified.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/forward_paper_v20/run_forward_paper_v20.py --as-of 2026-12-26
python3 -m unittest discover -s strategies/forward_paper_v20 -t .
```

Paper only, no network in tests or runner (local CSVs).
