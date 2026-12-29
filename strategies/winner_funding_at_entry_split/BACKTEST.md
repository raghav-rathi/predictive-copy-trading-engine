# winner_funding_at_entry_split — backtest (batch 80)

Window t in [1773525600000, 1798552800000); bars BTC/ETH 6952,
HYPE 6950. Pooled haircut (maker 9bp RT): 368 trades, net
$8,863.40, gross $11,528.36, fees $2,664.95, PF 1.46,
expectancy $24.09, win 41.6%, Sharpe 2.26, maxDD -3.4%.
Taker (11bp RT): net $8,246.11, gross $11,486.32, fees
$3,240.21, PF 1.42, expectancy $22.41. (Counted print is the
dow+hammer re-run extended 1 day from batch 79 — identical 368
trades / net, no new closes in the added day; NOT new alpha.
This diagnostic is on the same trades and is not double-counted.)

Entry-hour funding known for all 368 trades (0 unknown, 0 zero).
Haircut splits:

| split | bucket | trades | win% | net | PF | exp |
|---|---|---|---|---|---|---|
| sign | positive | 309 | 38.5 | $5,665.03 | 1.33 | $18.33 |
| sign | negative | 59 | 57.6 | $3,198.37 | 2.42 | $54.21 |
| tercile | T1 (lowest) | 123 | 48.0 | $5,606.90 | 2.00 | $45.58 |
| tercile | T2 | 123 | 39.0 | $1,440.44 | 1.21 | $11.71 |
| tercile | T3 (highest) | 122 | 37.7 | $1,816.07 | 1.26 | $14.89 |
| side | receives funding | 152 | 44.7 | $4,262.10 | 1.54 | $28.04 |
| side | pays funding | 216 | 39.4 | $4,601.30 | 1.41 | $21.30 |

Taker sensitivity: same shape (positive exp $16.68 / negative
$52.40; T1 $43.80 vs T2 $9.91 / T3 $13.44).

Hypothetical funding accrual if charged (rates in
(entry_t, exit_t], entry notional, long pays positive):
-$98.28 total, -$0.27/trade, -0.332bp of entry notional per
trade; net would fall $8,863.40 -> $8,765.13 (haircut).
Cross-check vs batch 66 funding_cost_audit (-0.34bp/trade):
direction and magnitude agree almost exactly.

Verdict: **PASS** the pre-registered gate (both sign buckets
positive expectancy, 309 and 59 trades >= 30). Honest read: the
pass hides a real asymmetry — negative-funding entries (16% of
trades) produce 36% of net at ~3x the expectancy, and the
lowest funding tercile dominates; funding sign is a regime label
correlated with crowding/trend, not a causal lever, and the
negative bucket is only 59 trades. The accrual itself is
negligible either way. In-sample selected book forward paper
contradicts; diagnostic only, no sizing implication.
