# carry_funding_sharpe — backtest (batch 73)

Basket (equal-weight, 282 complete UTC days, APR 7.34%, net
+$1,706 on $30k over the full 6,784h window): daily income
mean $6.03, sample std $3.51, median $6.38, min -$7.08
(2026-04-19), max +$17.87 (2026-09-21), 96.5% positive days
(10 negative), downside deviation $0.80/day. Annualized
(sqrt(365)) Sharpe 32.80 (gate >=1.0), Sortino 143.32.
Partial days 2026-03-14 (2h) and 2026-12-22 (14h) excluded.

Per coin ($10k each, 282 days): BTC APR 6.17%, mean
$1.69/day, std $1.45, 85.8% positive days (40 negative),
worst -$4.13 (2026-04-05), Sharpe 22.32, Sortino 60.31.
ETH 6.16%, mean $1.69, std $1.58, 85.1% positive (42
negative), worst -$4.49 (2026-04-16), Sharpe 20.36,
Sortino 45.19. HYPE 9.70%, mean $2.66, std $1.75, 96.5%
positive (10 negative), worst -$1.92 (2026-05-20), best
+$13.76 (2026-10-30), Sharpe 28.94, Sortino 335.17 — its
Sortino is inflated by a near-zero downside deviation
($0.15/day), not by a better trade.

Verdict: **PASS**, trivially — and that is the honest
headline: a >=1.0 gate on funding-income Sharpe is no hurdle
at all when 96.5% of days pay. These ratios describe the
income stream only; basis MTM, fees, borrow, margin and
liquidation risk are excluded, daily funding is serially
correlated so sqrt(365) overstates independence, and one
regime is in-sample. Do not size anything off Sharpe 32.8.
