# forward_paper_v4 (batch 62, OOS day 4)

Thin continuation of `forward_paper_v3`: dow+hammer × BTC/ETH/HYPE,
strict trade-through ALO, 9bp maker-haircut RT, OOS from
2026-12-07T14:00:00Z. Replay/fill/cost code is imported from v2,
not copied; v4 adds read-only seeding from v3's state into its own
`forward_week_ledger_v4.json`, accounting-invariant checks
(`risk.py`), open-position MTM reporting, and an idempotency
harness gate.

Day 4: 144 bars, **2 closed fills added** — both day-3 dow shorts
(ETH/HYPE) exited on signal, net +$296.23. Open positions: 0.
Cumulative OOS: 3 trades, net **+$170.51**, win 66.7%, PF 2.36.
Gate = harness integrity (PASS); PnL is evidence accumulation at
n=3, not a verdict. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/forward_paper_v4/run_forward_paper_v4.py --as-of 2026-12-11
python3 -m unittest strategies.forward_paper_v4.test_forward_paper_v4
```

Idempotent reruns (state byte-identical, v3 seed untouched).
Paper only, no network in tests or runner.
