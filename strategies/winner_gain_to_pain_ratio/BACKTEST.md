# winner_gain_to_pain_ratio — backtest (batch 79)

Window t in [1773525600000, 1798466400000); bars BTC/ETH 6928,
HYPE 6926. Pooled haircut (maker 9bp RT): 368 trades, net
$8,863.40, gross $11,528.36, fees $2,664.95, PF 1.46,
expectancy $24.09, win 41.6%, Sharpe 2.26, maxDD -3.4%.
Taker (11bp RT): net $8,246.11, gross $11,486.32, fees
$3,240.21, PF 1.42, expectancy $22.41. (Counted print is the
dow+hammer re-run extended 1 day from batch 78 — 368 vs 365
trades, net $8,863.40 vs $9,241.23; NOT new alpha. This
diagnostic is on the same trades and is not double-counted.)

Haircut monthly gain-to-pain = 12.17: 10 months (2026-03..
2026-12, Mar/Dec partial), 3 losing months summing -$728.52
against +$8,863.40 total. Monthly net: Mar $1,331.87, Apr
$2,803.46 (best), May -$492.59 (worst), Jun $2,222.03, Jul
-$32.00, Aug $426.65, Sep $732.19, Oct $1,131.06, Nov $944.67,
Dec -$203.93. Daily gain-to-pain = 0.545: 163 days with closes
(285-day span), 94 losing days summing -$16,262.42. Taker
sensitivity: monthly 9.19 (3 losing months, -$897.13), daily
0.500.

Verdict: **PASS** the pre-registered gate (monthly 12.17 >=
1.0). Honest read: the pass is a granularity artifact as much
as a result — monthly netting hides 94 losing days inside
mostly-winning months, and the daily ratio (0.55) says the book
gives back roughly $1.84 of losing-day PnL per $1 kept. With
only 3 losing months the monthly denominator is tiny; Schwager
rates >1.0 good and >2.0 excellent for real track records, but
this is an in-sample selected book forward paper contradicts.
Diagnostic only; no sizing implication.
