# carry_funding_acf_decay (batch 74)

FAIL (gate: basket lag-24h ACF >= 0.30 AND half-life >= 12h)
— split decision: basket lag-24 ACF is 0.375 (clears 0.30)
but the half-life is only 5.9h, half the gate. Funding levels
decay fast at short lags (basket ACF 0.760 @1h, 0.495 @6h,
0.418 @12h) yet keep a long shallow tail (0.254 @72h, 0.094
@168h). Per coin half-lives: BTC 9.1h, ETH 8.8h, HYPE 2.4h —
HYPE funding is the highest (9.69% APR) and the least
persistent. Basket APR 7.34%, net +$1,712 on $30k over 6,808h.

Read: today's funding level says something about tomorrow
(lag-24 ACF 0.375) but the level itself mean-reverts within
hours — conditioning deployment on the instantaneous level
needs a smoothed/regime estimate, not the raw print.
Funding-income diagnostic only; spot leg/basis/fees not
modelled.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_acf_decay/run_carry_funding_acf_decay.py
python3 -m unittest discover -s strategies/carry_funding_acf_decay -t .
```

Paper only, no network in tests or runner (local CSVs).
