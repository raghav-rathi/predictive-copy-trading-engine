# forward_paper_v6 (batch 64, OOS day 6)

Thin continuation of `forward_paper_v5`: dow+hammer × BTC/ETH/HYPE,
strict trade-through ALO, 9bp maker-haircut RT, OOS from
2026-12-07T14:00:00Z. Replay/fill/cost code is imported from v2,
not copied; v6 adds read-only seeding from v5's state into its own
`forward_week_ledger_v6.json`, accounting-invariant checks
(`risk.py`), open-position MTM reporting, and an idempotency
harness gate.

Day 6: 144 bars, **0 closed fills added, 0 open positions** — a
second consecutive quiet day (no new entries posted either;
cumulative entry stats unchanged from day 5). Cumulative OOS
unchanged: 3 trades, net **+$170.51**, win 66.7%, PF 2.36.
Gate = harness integrity (PASS); PnL is evidence accumulation at
n=3, not a verdict. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/forward_paper_v6/run_forward_paper_v6.py --as-of 2026-12-13
python3 -m unittest strategies.forward_paper_v6.test_forward_paper_v6
```

Idempotent reruns (state byte-identical, v5 seed untouched).
Paper only, no network in tests or runner.
