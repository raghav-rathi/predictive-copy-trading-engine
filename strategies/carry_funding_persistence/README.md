# carry_funding_persistence (batch 65)

Does the ledger carry-v2 trigger (trailing-24h mean funding
> 0.0025%/hr) predict next-7d funding? Hourly funding
BTC/ETH/HYPE, window [1773525600000, 1797256800000),
non-overlapping episodes, upper-bound (funding only).

Verdict: **FAIL** on episode count — the trigger almost never
fires: BTC 0 episodes, ETH 0, HYPE 6 (conditional next-7d APR
16.43%, 100% forward-positive) vs gate >=30 episodes. In this
regime the persistence gate is a HYPE-only rarity, which is
why always-on beat selective carry in batch 61. See
CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/carry_funding_persistence/run_carry_funding_persistence.py
python3 -m unittest strategies.carry_funding_persistence.test_carry_funding_persistence
```

Paper only, no network in tests or runner (local funding CSVs).
