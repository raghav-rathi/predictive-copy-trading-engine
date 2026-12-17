# carry_breakeven_drag (batch 68)

Spot-drag APR at which always-on funding carry (short perp +
long spot, 11bp maker RT once) breaks even and clears the
ledger's 4.5% net-APR deployment gate, per coin and basket.

Verdict: **PASS** — basket drag-at-4.5% is 2.67% APR (gate
>=2%), zero-breakeven drag 7.17%; every coin positive. But
BTC/ETH alone absorb only 1.49%/1.47% drag before dropping
under 4.5% — the basket pass is HYPE-carried (5.05%). Upper
bound, APR on notional (~half on total capital at 1x).

```bash
python3 strategies/carry_breakeven_drag/run_carry_breakeven_drag.py
python3 -m unittest discover -s strategies/carry_breakeven_drag -t .
```

Paper only, no network in tests or runner (local funding cache).
