# carry_weekend_funding — backtest (batch 69)

Basket: weekday APR 7.47%, weekend 6.94%, ratio 0.93;
positive share 86% weekday / 83% weekend. Per coin ratios:
BTC 0.88 (6.36% -> 5.60%), ETH 0.96 (6.20% -> 5.93%),
HYPE 0.94 (9.87% -> 9.28%).

Verdict: **PASS** by a wide margin. Perp funding does not
take weekends off — the discount is ~7% relative, not the
40% a dead weekend would imply. Carry APR annualisation
needs no weekend haircut; the binding carry constraints
remain spot drag (batch 68) and leverage/liquidation
(batch 67), not the calendar.
