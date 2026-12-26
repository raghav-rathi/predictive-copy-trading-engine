# winner_sprt_forward — backtest (batch 77)

Window t in [1773525600000, 1798293600000); bars BTC/ETH 6880,
HYPE 6878. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, sd $176.40, median -$32.62, win 42.0%,
Sharpe 2.40, maxDD -3.4%. Taker (11bp RT): net $8,760.91,
gross $11,966.62, fees $3,205.72, PF 1.46, expectancy $24.07,
sd $175.55. (Counted print is the dow+hammer re-run extended
1 day from batch 76 — no new closes, identical pooled totals;
NOT new alpha. This diagnostic is on the same trades and is
not double-counted.)

SPRT (H0: expectancy <= 0 vs H1: expectancy = mu $25.76,
sigma $176.40, alpha = beta = 0.05, A = ln(19) = 2.9444,
B = -2.9444), forward cum -$1,180.22 at n=16 (avg -$73.76/
trade): LLR = -1.1477, decision "continue" — 1.7968 above B,
4.0921 below A. Each further trade earning exactly mu adds
only +0.01066 to the LLR, so crossing A takes 384 additional
trades at full in-sample expectancy (exact 383.8; cum would
reach +$8,712.24). Cumulative-net thresholds: by n=20, cum
<= -$3,299.11 crosses B (decisive against) and cum >=
+$3,814.34 crosses A; by n=30, <= -$3,170.30 / >= +$3,943.15;
by n=50, <= -$2,912.69 / >= +$4,200.77. Taker sensitivity
(mu $24.07, sigma $175.55): LLR -1.0722, still "continue",
428 additional trades at mu to cross A.

Verdict: **PASS** the pre-registered gate (LLR -1.1477 >
B -2.9444). Honest read: this is the weakest form of pass —
the SPRT is simply underpowered at n=16 with sigma/mu ~ 6.8,
so neither hypothesis is close to acceptance and H1 cannot be
accepted on any realistic forward horizon (384 trades at full
in-sample expectancy). The forward avg (-$73.76/trade) is
nearly 3x mu below zero; "continue" reflects noise, not
support. Selection caveat stands (Bonferroni p~0.75, batch
62); forward paper remains the arbiter, no sizing up.
