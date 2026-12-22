# carry_funding_monthly_seasonality — backtest (batch 73)

Basket (equal-weight, 6,784 aligned hours, APR 7.34%, net
+$1,706 on $30k): full-month APRs Apr 1.28%, May 6.04%,
Jun 7.72%, Jul 9.50%, Aug 9.57%, Sep 9.36%, Oct 8.97%,
Nov 6.94% — spread 8.30pp (gate <=6.0pp). Shares of total
net income: Apr 1.8%, May 9.0%, Jun 11.2%, Jul 14.2%,
Aug 14.3%, Sep 13.5%, Oct 13.4%, Nov 10.0%. Partial months
(flagged, excluded from gate): Mar 5.21% APR over 410h,
4.3% of net; Dec 7.94% over 518h, 8.3% of net.

Per coin ($10k each): BTC APR 6.17%, net +$478, full-month
spread 10.32pp (Apr -0.85% to Jul 9.47%; April share -1.5%).
ETH 6.16%, +$477, spread 10.60pp (Apr -0.41% to Sep 10.19%).
HYPE 9.70%, +$751, spread 8.86pp (Apr 5.08% to Jun 13.95%) —
HYPE never had a negative month and its worst month still
paid 5.08% APR, which is what kept the basket's April
positive at all. All three coins agree April was the worst
full month; best months disagree (Jul/Sep/Jun).

Verdict: **FAIL**. By the pre-registered gate, carry income
in this window does depend on season: a holder starting in
April earned ~1.3% APR basket (negative on BTC/ETH) while
Jul–Oct paid ~9–9.6%. Caveats: one observation per calendar
month in a single regime, so this is as much "April 2026 was
a weak-funding episode" as true seasonality — do not trade a
calendar overlay on it. Funding only (spot drag/fees/
liquidation not modelled); monthly APR annualizes one
month's mean rate and is not a forecast.
