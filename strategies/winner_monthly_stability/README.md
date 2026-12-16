# winner_monthly_stability (batch 67)

Exit-month (UTC) partition of the pooled dow+hammer closed
trades: per-month trades/net/gross/fees/win%/PF/expectancy/
share of total net. Diagnostic only — months sum to the pooled
book, never independent capital.

Verdict: **PASS** — 8/10 qualifying months (>=10 trades)
net-positive (80% vs 70% gate), largest month 2026-04 at 26.6%
of the $10,555.77 pooled haircut net (354 trades, PF 1.60;
taker $9,937.10, PF 1.56, same 8/10). Losers named: 2026-05
-$492.59, 2026-07 -$32.00. Front-loaded (Mar+Apr+Jun = 60.2%
of net) — stable, not uniform. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_monthly_stability/run_winner_monthly_stability.py
python3 -m unittest discover -s strategies/winner_monthly_stability -t .
```

Paper only, no network in tests or runner (local CSVs).
