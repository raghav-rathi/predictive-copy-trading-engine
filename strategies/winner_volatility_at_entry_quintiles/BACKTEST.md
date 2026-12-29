# winner_volatility_at_entry_quintiles — backtest (batch 80)

Window t in [1773525600000, 1798552800000); bars BTC/ETH 6952,
HYPE 6950. Pooled haircut (maker 9bp RT): 368 trades, net
$8,863.40, gross $11,528.36, fees $2,664.95, PF 1.46,
expectancy $24.09, win 41.6%, Sharpe 2.26, maxDD -3.4%.
Taker (11bp RT): net $8,246.11, gross $11,486.32, fees
$3,240.21, PF 1.42, expectancy $22.41. (Counted print is the
dow+hammer re-run extended 1 day from batch 79 — identical 368
trades / net, no new closes in the added day; NOT new alpha.
This diagnostic is on the same trades and is not double-counted.)

Entry vol = stdev(ddof=1) of trailing 72 hourly log returns,
annualized x sqrt(24*365). All 368 trades had a full trailing
window (0 excluded). Haircut quintiles (by trade count):

| Q | vol_ann range | med | trades | win% | net | share | PF | exp |
|---|---|---|---|---|---|---|---|---|
| Q1 | 0.134–0.341 | 0.276 | 74 | 39.2 | $444.92 | 5.0% | 1.11 | $6.01 |
| Q2 | 0.342–0.449 | 0.384 | 74 | 44.6 | $2,855.03 | 32.2% | 1.83 | $38.58 |
| Q3 | 0.451–0.542 | 0.486 | 74 | 36.5 | $2,344.16 | 26.4% | 1.55 | $31.68 |
| Q4 | 0.543–0.735 | 0.634 | 73 | 45.2 | $1,549.57 | 17.5% | 1.44 | $21.23 |
| Q5 | 0.741–1.551 | 0.912 | 73 | 42.5 | $1,669.73 | 18.8% | 1.45 | $22.87 |

Coin mix confirms the vol/coin confound: Q1 = 53 BTC / 21 ETH /
0 HYPE; Q5 = 5 BTC / 13 ETH / 55 HYPE. Taker sensitivity: same
shape, Q5 share 19.5%, all quintiles positive (Q1 exp $3.36).

Verdict: **PASS** the pre-registered gate (Q5 share 18.8% < 60%
and 5/5 quintiles positive expectancy). Honest read: the book
does not need volatility to make money — expectancy peaks in
mid-vol Q2 and the lowest-vol quintile is the weakest, the
opposite of a vol-concentration story; consistent with batch 62's
volatility_regime_gate PASS and distinct from batch 64's
volume-gate FAIL (this is vol, not volume). But quintile cutoffs
are full-sample and Q5≈HYPE, so this is concentration anatomy on
an in-sample selected book forward paper contradicts, not a
tradeable vol filter. Diagnostic only; no sizing implication.
