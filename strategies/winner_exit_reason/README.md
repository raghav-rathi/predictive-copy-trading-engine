# winner_exit_reason (batch 65)

Exit-reason decomposition of the pooled dow+hammer book
(haircut 9bp primary; pooled 354 trades +$10,555.77 PF 1.60).

Verdict: **FAIL** — signal exits are 100.3% of pooled net
(59tr +$10,583.57 PF 32.11); stop exits (295tr) net -$27.80,
PF 1.00. No target/max-hold exits occur in this window. The
book's entire net is booked when the signal flips; stops are
breakeven insurance in-sample. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_exit_reason/run_winner_exit_reason.py
python3 -m unittest strategies.winner_exit_reason.test_winner_exit_reason
```

Paper only, no network in tests or runner (local candle CSVs).
