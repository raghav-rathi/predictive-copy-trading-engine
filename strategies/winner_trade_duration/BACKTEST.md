# winner_trade_duration — backtest (batch 73)

Window t in [1773525600000, 1797948000000); bars BTC/ETH 6784,
HYPE 6782. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Same pooled
dow+hammer book re-run extended 1 day from batch 72 — no new
closes in the extra day, print identical; NOT new alpha.)

Hold time (haircut): pooled mean 15.9h, median 14.0h, p10
2.0h, p90 30.0h, max 109h. Dow: mean 12.9h, median 13h, max
24h (its time exit caps duration). Hammer: mean 22.0h,
median 15h, p90 48h, max 109h. By coin means are 15.8-16.1h
all three; longs median 12h vs shorts 15h.

Correlation duration vs net PnL: pooled Pearson +0.466,
Spearman +0.627; dow +0.587/+0.673, hammer +0.469/+0.599;
by coin +0.41 (ETH) to +0.66 (HYPE); long +0.462, short
+0.520. Taker pooled +0.467/+0.628 — cost model irrelevant.

Expectancy by bucket (haircut): <=4h n=74 exp -$78.63
(win 17.6%); 4-12h n=94 exp -$47.28 (19.1%); 12-24h n=149
exp +$88.53 (61.1%); 24-72h n=39 exp +$134.54 (69.2%);
>72h n=5 exp +$315.86 (80.0%). The <=12h half of the book
(168 trades) nets -$10,262.84; the >12h half nets
+$20,018.00.

Verdict: **FAIL** the pre-registered gate (|+0.466| > 0.20).
Honest read: duration explains ~22% of per-trade PnL variance
(Pearson) and the monotone relation is stronger still. This
is substantially exit-rule endogeneity — losing trades hit
stops within hours, winning trades survive to time/target
exits (dow's 24h cap makes its split near-mechanical), so it
does not prove time in market itself pays. But it does mean
per-trade expectancy is not a duration-free signal measure,
echoing batch 65's winner_hold_time FAIL (short holds bleed).
Selection caveat stands: Bonferroni p~0.75 (batch 62);
forward paper remains the arbiter.
