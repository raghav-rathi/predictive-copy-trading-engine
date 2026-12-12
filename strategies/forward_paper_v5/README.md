# forward_paper_v5 (batch 63, OOS day 5)

Thin continuation of `forward_paper_v4`: dow+hammer × BTC/ETH/HYPE,
strict trade-through ALO, 9bp maker-haircut RT, OOS from
2026-12-07T14:00:00Z. Replay/fill/cost code is imported from v2,
not copied; v5 adds read-only seeding from v4's state into its own
`forward_week_ledger_v5.json`, accounting-invariant checks
(`risk.py`), open-position MTM reporting, and an idempotency
harness gate.

Day 5: 144 bars, **0 closed fills added, 0 open positions** — a
quiet day (no new entries posted either; cumulative entry stats
unchanged from day 4). Cumulative OOS unchanged: 3 trades, net
**+$170.51**, win 66.7%, PF 2.36. Gate = harness integrity
(PASS); PnL is evidence accumulation at n=3, not a verdict.
See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/forward_paper_v5/run_forward_paper_v5.py --as-of 2026-12-12
python3 -m unittest strategies.forward_paper_v5.test_forward_paper_v5
```

Idempotent reruns (state byte-identical, v4 seed untouched).
Paper only, no network in tests or runner.
