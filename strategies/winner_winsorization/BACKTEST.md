# winner_winsorization — backtest (batch 73)

Window t in [1773525600000, 1797948000000); bars BTC/ETH 6784,
HYPE 6782. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Same pooled
dow+hammer book re-run extended 1 day from batch 72 — no new
closes, print identical; NOT new alpha.)

Haircut pooled winsorization of per-trade net PnL: raw
expectancy $27.02 PF 1.53; 1%/99% clip [-$135.01, +$581.38]
(4+4 clipped) -> $24.43, PF 1.48, net $8,817.83; 5%/95% clip
[-$127.15, +$361.68] (18+18 clipped) -> $18.14, PF 1.36, net
$6,547.62 (~67% of raw expectancy retained). Trimmed variants
are much weaker: 1%/99% trim $19.92 PF 1.40 (n=353), 5%/95%
trim $7.16 PF 1.15 (n=325) — dropping the tails instead of
clipping them removes most of the edge, consistent with batch
68's concentration finding. Per underlying 5%/95% winsorized:
dow $18.04 PF 1.37, hammer $17.39 PF 1.33 (hammer trimmed 5%
only $4.09 PF 1.08). Taker pooled 5%/95% winsorized $16.60
PF 1.33.

Verdict: **PASS** the pre-registered gate (5% winsorized
expectancy $18.14 > 0, PF 1.36 >= 1.10). Honest read: the mean
survives symmetric tail clipping at both levels and in both
underlyings, so it is not carried solely by a few extreme
wins — but the trim results show the right tail still does
heavy lifting, and clipped returns are not tradeable. None of
this undoes selection: Bonferroni p~0.75 (batch 62) stands,
forward paper (cum -$765.78, n=13) remains the arbiter, no
sizing up.
