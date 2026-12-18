# winner_expectancy_decay — Calibration (batch 69)

## Question
Monthly/rolling audits (batch 67) suggested expectancy roughly
halved first-to-final window. Partitioned by trade count (not
calendar), how fast is expectancy decaying, and is the most
recent third still carrying a real edge?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) last-third (by exit-time order) expectancy
> $0/trade; (2) last-third expectancy >= 40% of first-third
expectancy. Fails closed if first-third expectancy <= 0 (ratio
undefined — reported, not hidden).

## Method
Sort pooled trades by exit_t; split into 3 contiguous blocks of
near-equal count; per-block trades/net/expectancy/win%/PF; OLS
slope of per-trade net on trade index ($ per 100 trades) with
its t-stat; first-vs-last block expectancy ratio. Taker
sensitivity reported, gate on haircut only.

## Limitations
Blocks are ex-post partitions of an in-sample book; decay here
mixes regime change with selection (the winners were chosen on
this same window). Slope t-stat assumes iid trades, which
streak analysis (batch 64) already rejected — treat as scale,
not inference.

Result: PASS — last-third expectancy $21.87 is 52% of first-third $41.88 (gate >=40%) and positive; decay is real but plateaued: blocks 2 and 3 are flat ($21.75 -> $21.87), slope -$7.72/100 trades (t=-0.85, not significant).
