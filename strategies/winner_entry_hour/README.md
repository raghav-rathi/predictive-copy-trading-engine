# winner_entry_hour (batch 65)

Entry-hour (UTC) anatomy of the pooled dow+hammer book (haircut
9bp primary; pooled 354 trades +$10,555.77 PF 1.60).

Verdict: **FAIL** — only 2 blocks with >=30 trades are
net-positive and the 00-05Z block is 79.3% of pooled net.
Concentration is structural, not session alpha: dow enters at
00:00 UTC by construction (243 of 354 entries at hour 0,
+$6,788). Hammer's scattered entries cannot dilute it. See
CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_entry_hour/run_winner_entry_hour.py
python3 -m unittest strategies.winner_entry_hour.test_winner_entry_hour
```

Paper only, no network in tests or runner (local candle CSVs).
