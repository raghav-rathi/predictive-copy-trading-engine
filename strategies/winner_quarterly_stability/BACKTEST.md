# winner_quarterly_stability — backtest (batch 80)

Window t in [1773525600000, 1798552800000); bars BTC/ETH 6952,
HYPE 6950. Pooled haircut (maker 9bp RT): 368 trades, net
$8,863.40, gross $11,528.36, fees $2,664.95, PF 1.46,
expectancy $24.09, win 41.6%, Sharpe 2.26, maxDD -3.4%.
Taker (11bp RT): net $8,246.11, gross $11,486.32, fees
$3,240.21, PF 1.42, expectancy $22.41. (Counted print is the
dow+hammer re-run extended 1 day from batch 79 — identical
368 trades / $8,863.40: the extra day closed no new trades.
NOT new alpha. This diagnostic is on the same trades and is
not double-counted.)

Haircut by exit quarter: 2026Q1 (partial, ~2.5-week stub from
Mar 14) 17 trades, win 64.7%, net $1,331.87, PF 4.48,
expectancy $78.35 — below the 20-trade gate floor, so reported
but NOT gated. 2026Q2: 118 trades, win 45.8%, net $4,532.89,
PF 1.88, expectancy $38.41. 2026Q3: 125 trades, win 36.0%, net
$1,126.83, PF 1.15, expectancy $9.01. 2026Q4 (partial, ends
Dec 29): 108 trades, win 39.8%, net $1,871.80, PF 1.29,
expectancy $17.33. Taker sensitivity: Q1 $77.23, Q2 $36.88,
Q3 $7.18, Q4 $15.59 expectancy — same signs, same ordering.

Verdict: **PASS** the pre-registered gate (all qualifying
quarters Q2/Q3/Q4 positive expectancy). Honest read: stability
of sign, not of magnitude — expectancy fell ~4x from Q2 to Q3
and Q2 alone contributes 51% of total net ($4,532.89 of
$8,863.40); Q3's PF 1.15 is thin. The ungated Q1 stub has the
highest expectancy of any quarter, so the gate never actually
tests the book's best stretch, and with only three gated
quarters this is weak evidence of durability. In-sample
selected book that forward paper contradicts. Diagnostic only;
no sizing implication.
