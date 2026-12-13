# Winner streak runs — backtest (batch 64, real cache numbers)

Window [1773525600000, 1797170400000): 2026-03-14 22:00 →
2026-12-13 14:00 UTC excl. (BTC/ETH 6,568 bars, HYPE 6,566).
Primary cost model **maker-haircut 9bp RT** (0.015% maker fee/side
+ 0.03% adverse-selection haircut/side); taker 11bp RT sensitivity.
Baseline pooled book: 351 trades, win 43.6%, gross +$13,418.93,
fees $2,565.33, net **+$10,853.60**, PF 1.63, expectancy $30.92,
Sharpe 2.82, maxDD −3.4% (dow 231 trades net +$7,252.36 PF 1.67;
hammer 120 trades net +$3,601.24 PF 1.56) — same trade set as
batch 63; the extra day added no closed trades.

Method (pre-registered): pooled closed trades ordered by exit
time; win = net > 0. Runs test (Wald–Wolfowitz, no continuity
correction), lag-1 autocorrelation of net PnL, longest streaks vs
seeded permutation (2000 shuffles, seed 64002), PnL after win/loss.

## Pooled book (haircut)

| stat | value |
|---|---|
| trades / wins / losses | 351 / 153 / 198 |
| runs (expected under iid) | **125 (173.6)** |
| runs-test z / p | **−5.28 / 1.3e-07** |
| lag-1 autocorrelation (net PnL) | **+0.378** |
| longest win streak | 7 (perm mean 6.51, p95 9, P(≥obs) 0.432) |
| longest loss streak | **17** (perm mean 9.28, p95 13, P(≥obs) 0.008) |
| after a win | n=152, mean **+$92.92**, win rate 59.2% |
| after a loss | n=198, mean **−$16.83**, win rate 31.3% |

Outcomes cluster hard: far fewer runs than iid, next trade after
a win is worth +$110/trade more than after a loss.

## By underlying (haircut) — the dependence is all dow

| book | n | W/L | runs (exp) | z | p | lag-1 | long W (perm mean) | long L (perm mean) | after-W $ | after-L $ |
|---|---|---|---|---|---|---|---|---|---|---|
| day_of_week_effect | 231 | 103/128 | 75 (115.1) | **−5.36** | 8.4e-08 | **+0.436** | 8 (6.22) | 15 (8.27, P≥ 0.011) | +92.47 (63.7% win) | −17.52 (28.9% win) |
| hammer | 120 | 50/70 | 59 (59.3) | −0.06 | 0.950 | −0.031 | 4 (5.02) | 7 (7.70) | +17.80 (42.0% win) | +40.41 (42.0% win) |

hammer is textbook iid on every statistic. dow is the opposite.

## Taker sensitivity (11bp RT)

Identical signs, near-identical stats: pooled z = −5.28,
lag-1 = +0.378, longest loss streak 17 (P≥ 0.008), after-win
+$90.95 vs after-loss −$18.43; dow z = −5.36, lag-1 +0.435;
hammer z = −0.06, lag-1 −0.032. Cost model does not change the
read.

## Verdict

Gate **FAIL** on both legs: |z| = 5.28 ≥ 1.96 and |lag-1| =
0.378 ≥ 0.15, haircut model. Serial dependence is present and
large in the pooled book.

Honest interpretation: this is mostly **structural clustering,
not a timing signal**. dow fires the same weekday signal on
BTC/ETH/HYPE simultaneously (77 trades per coin, same weeks), so
its pooled exit-time sequence is triplets of near-simultaneous,
same-direction, correlated trades — wins and losses arrive in
batches by construction. That fully explains dow's z = −5.36
while hammer (coin-specific pattern entries) is clean. Two
consequences that do bite: (1) the pooled book's effective
sample size is far below 351 — dow contributes ~77 independent
weekly bets, not 231 trades — so expectancy/Sharpe significance
reads that assume iid trades overstate confidence; (2) drawdowns
will cluster (17-loss pooled streak vs 9.3 expected iid), which
matters for sizing even if it is not exploitable. A
streak-chasing overlay on exit-time order would mostly be
chasing the same week's other coins, already in the book — no
free lunch claimed. In-sample diagnostic on selection-biased
winners; the forward paper clock remains the arbiter.
