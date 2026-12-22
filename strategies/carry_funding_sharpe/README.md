# carry_funding_sharpe (batch 73)

PASS — daily funding income is extremely steady: basket
annualized daily Sharpe 32.80 (gate >=1.0) and Sortino
143.32 over 282 complete UTC days (partial 2026-03-14 and
2026-12-22 excluded), mean $6.03/day, std $3.51/day, median
$6.38/day, 96.5% positive days (10 negative), worst day
-$7.08 (2026-04-19), best +$17.87 (2026-09-21). Basket APR
7.34%, net +$1,706 on $30k.

Read the caveat before quoting the Sharpe: this is the
Sharpe of the funding-income stream alone, NOT a portfolio
Sharpe — spot/perp basis MTM, fees, borrow, margin and
liquidation risk are excluded and dominate the trade's true
risk. The gate passing by 30x says daily funding rarely
goes negative, nothing about whether the position is safe.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_sharpe/run_carry_funding_sharpe.py
python3 -m unittest discover -s strategies/carry_funding_sharpe -t .
```

Paper only, no network in tests or runner (local CSVs).
