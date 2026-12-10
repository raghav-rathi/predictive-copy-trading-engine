# forward_paper_v3 (batch 61, OOS day 3)

Thin continuation of `forward_paper_v2`: dow+hammer × BTC/ETH/HYPE,
strict trade-through ALO, 9bp maker-haircut RT, OOS from
2026-12-07T14:00:00Z. Replay/fill/cost code is imported from v2,
not copied; v3 adds read-only seeding from v2's state into its own
`forward_week_ledger_v3.json` plus an idempotency harness gate.

Day 3: 144 bars, 0 closed fills added, 2 dow shorts opened
(ETH/HYPE, MTM +$132.35), cumulative OOS 1 trade / −$125.72.
Gate = harness integrity (PASS); PnL is evidence accumulation.
See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/forward_paper_v3/run_forward_v3.py --as-of 2026-12-10
python3 -m unittest strategies.forward_paper_v3.test_forward_paper_v3
```

Idempotent reruns; latency probe opt-in (`--measure-latency`, off
by default). Paper only, no network in tests.
