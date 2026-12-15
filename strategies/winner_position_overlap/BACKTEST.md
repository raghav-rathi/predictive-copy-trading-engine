# winner_position_overlap — backtest (batch 66)

Window t in [1773525600000, 1797343200000), 6,616h. Pooled
dow+hammer, haircut 9bp RT: 354 trades, net +$10,555.77,
PF 1.60, expectancy $29.82 (taker 11bp: +$9,937.10, PF 1.56;
concurrency identical — same trades). Intervals [entry_t,
exit_t), exact event sweep.

## Concurrency (share of window time)

| Open positions | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Time share | 55.2% | 21.9% | 8.6% | 10.3% | 3.4% | 0.5% |

Max concurrency **5** of a structural 6; mean 0.87. The 3-open
plateau (10.3%) is the dow signal firing all 3 coins at once —
concurrency is bimodal (flat or a 3-coin cluster), not smooth.

## Gross notional exposure (entry_px x qty, not MTM)

Time-weighted mean $6,475, median $0, p95 $25,639, max
$67,552; mean when invested $14,452. Above $30k only 2.5% of
the time, above the $60k base 0.24%. So the $60k base is
over-capitalized on average (~11% mean utilization) yet the
peak gross notional exceeds it — sizing is driven by rare
5-position clusters at up to 3x leverage per sub-book, not by
typical occupancy. Capital could be shared across sub-books
(margin pooling) far more aggressively than 6x$10k silos, but
a hard $60k gross cap would clip the peak cluster.

## Overlap decomposition (overlapping pairs / summed overlap h)

Coin pairs: BTC|ETH 123 / 1,423h, ETH|HYPE 120 / 1,280h,
BTC|HYPE 122 / 1,246h; same-coin (dow+hammer) BTC 13 / 95h,
ETH 11 / 89h, HYPE 19 / 193h. Underlying pairs: dow-dow
234 / 2,574h (the 3-coin clusters), dow-hammer 136 / 1,135h,
hammer-hammer 38 / 617h. Overlap is overwhelmingly dow's own
cross-coin clustering, not the two strategies colliding.

## Entry-context PnL (positions already open at entry)

| Context | Trades | Net | Expectancy | PF |
|---|---|---|---|---|
| Entered flat | 243 | +$8,757.98 | $36.04 | 1.74 |
| 1 already open | 79 | +$1,111.93 | $14.08 | 1.28 |
| 2 already open | 20 | +$226.14 | $11.31 | 1.23 |
| 3+ already open | 12 | +$459.72 | $38.31 | 1.68 |

Entries into an already-busy book earn less per trade (small
samples at 2/3+; descriptive, not gated). Inclusive
same-timestamp counting (dow cluster mates count): entered
"2 open" is the modal bucket (179 trades, +$7,128.23,
exp $39.82) — the cluster itself is where the money is.

## Gate

Pre-registered: max concurrency <= 4 AND >= 25% flat.
**FAIL**: 5 > 4; flat 55.2% passes easily. Honest reading:
the book is idle most of the time but cannot be run on a
4-position cap without dropping real cluster trades; the
$60k base question is about peak margin, not average use.
