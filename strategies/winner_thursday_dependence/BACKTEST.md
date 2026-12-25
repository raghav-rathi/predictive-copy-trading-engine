# winner_thursday_dependence — backtest (batch 76)

Window t in [1773525600000, 1798207200000); bars BTC/ETH 6856,
HYPE 6854. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, win 42.0%, Sharpe 2.40, maxDD -3.4%.
Taker (11bp RT): net $8,760.91, PF 1.46. (Counted print is the
dow+hammer re-run extended 1 day from batch 75 — 1 new close
lost -$118.32; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Haircut per entry weekday (UTC). Dow trades Mon/Thu only, by
construction: Mon 120 trades net $450.82 exp $3.76 PF 1.07;
Thu 123 trades net $5,385.07 exp $43.78 PF 1.96; Tue/Wed/Fri/
Sat/Sun zero dow trades. Thursday share of dow net = 92.3%
(batch 49: ~75%; batch 64: 84.7% — concentration is rising as
the Monday leg decays toward breakeven). Pooled by weekday:
Mon 134 / $1,161.70 / $8.67; Tue 20 / $1,409.77 / $70.49;
Wed 26 / $216.47 / $8.33; Thu 138 / $5,642.37 / $40.89;
Fri 17 / -$667.36 / -$39.26; Sat 19 / $2,145.49 / $112.92;
Sun 10 / -$531.20 / -$53.12 (hammer-driven off-days, small n).
Leave-Thursday-out pooled: 226 trades, net $3,734.86,
exp $16.53, PF 1.30, win 38.5%. Leave-Thursday-out dow alone:
+$450.82, PF 1.07 — barely above water. Taker sensitivity:
Thursday share 95.5%, leave-Thursday-out pooled +$3,342.95,
PF 1.27 — same verdict.

Verdict: **FAIL** the pre-registered gate (ex-Thursday pooled
net > $0 holds, but Thursday share 92.3% > 60% cap). Honest
read: the pooled book is not Thursday-fragile in dollars —
hammer carries the ex-Thursday slice — but dow, the larger
registry winner, is effectively a single-weekday bet whose
Monday leg contributes almost nothing. Any forward-paper
judgement on dow is a judgement on Thursday shorts repeating.
Selection caveat stands: Bonferroni p~0.75 (batch 62), forward
paper remains the arbiter, no sizing up.
