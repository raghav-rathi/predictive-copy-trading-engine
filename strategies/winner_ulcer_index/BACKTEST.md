# winner_ulcer_index — backtest (batch 75)

Window t in [1773525600000, 1798120800000); bars BTC/ETH 6832,
HYPE 6830. Pooled haircut (maker 9bp RT): 363 trades, net
$9,495.55, gross $12,128.16, fees $2,632.61, PF 1.51,
expectancy $26.16, win 42.1%, Sharpe 2.42, maxDD -3.4%.
Taker (11bp RT): net $8,879.22, PF 1.47. (Counted print is the
dow+hammer re-run extended 1 day from batch 74 — 2 new closes
lost -$259.61; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Haircut daily-curve pain ($60k base, exit-day booking): pooled
Ulcer 1.115%, pain 0.789%, maxDD 3.153%, annualised return
21.03%, Martin 18.86, underwater 79.7% of 281 days. Dow: Ulcer
1.039%, Martin 12.58, underwater 81.1%. Hammer: Ulcer 0.651%,
Martin 12.20, underwater 82.8%. Taker pooled Ulcer 1.151%,
Martin 17.06.

Verdict: **PASS** the pre-registered gate, with the Martin leg
discounted as flattering (annualised in-sample return over a
short window; cf. batch 69's discounted Sortino). The Ulcer
read is real: drawdowns are shallow (~1.1% RMS) but the book
sits below its peak four days out of five — duration pain, not
depth pain, exactly as batch 70's 77.9% underwater share said.
Selection caveat stands: Bonferroni p~0.75
(batch 62), forward paper (cum -$1,077.55, n=15, PF 0.22 after
OOS day 17) remains the arbiter, no sizing up.
