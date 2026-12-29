# carry_basket_weighting_sweep (batch 80)

FAIL (close) — tilting toward last month's funding payer helps,
but not by enough to clear the pre-registered bar. Always-on
$30k basket, monthly rebalance, 9bp RT, 2%/yr drag: equal-weight
net APR 5.26% (gross 7.37%); funding-proportional net 5.72%
(gross 7.95%, turnover 1.04x basket over 9 rebalances, cost
$28) — an edge of +0.46pp vs the >0.5pp gate; inverse-volatility
net 4.95% (gross 7.18%), worse than equal. The tilt works by
overweighting HYPE (avg weight 0.47 vs 0.33 equal; HYPE paid
$771 of the equal-weight $1,755 funding), so the "edge" is
mostly a concentrated bet on the richest payer persisting —
exactly what one 9.5-month climate cannot prove.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_basket_weighting_sweep/run_carry_basket_weighting_sweep.py
python3 -m unittest discover -s strategies/carry_basket_weighting_sweep -t .
```

Paper only, no network in tests or runner (local CSVs).
