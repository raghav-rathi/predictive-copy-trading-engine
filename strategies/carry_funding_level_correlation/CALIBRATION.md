# carry_funding_level_correlation — Calibration (batch 74)

## Question
Is funding carry one factor or three diversifying streams?
How correlated are hourly funding-rate LEVELS across BTC, ETH
and HYPE — if levels move together, a 3-coin carry basket is
one bet in three wrappers and its income variance does not
diversify away; if they are near-independent, the basket
genuinely smooths the income stream.

## Gate (pre-registered, before running)
PASS iff the mean pairwise hourly Pearson correlation of
funding-rate levels (BTC-ETH, BTC-HYPE, ETH-HYPE, common
timestamps) is >= 0.30 — i.e. carry is materially
single-factor. FAIL means levels are weakly coupled and the
basket diversifies. The gate is not tuned after seeing the
numbers; either verdict is reported as-is.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-74 window t in [1773525600000, 1798034400000),
always-on short perp + long spot, $10k/coin accounting
context (correlation is scale-free; notional only sets the
APR context). Per pair: Pearson and Spearman (average-rank,
ties averaged) correlation of hourly levels. Also daily-mean
funding correlations: hourly rates averaged within complete
UTC days (24 aligned hours; partial edge days excluded),
then the same pairwise Pearson/Spearman on daily means.
Per-coin mean funding APR (mean hourly rate * 8760) and
hourly-rate std for context; equal-weight basket APR.

## Limitations
Funding-income diagnostic only: the spot leg, basis MTM,
fees, borrow, margin and liquidation risk are not modelled.
Level correlation is not income-shock correlation at every
horizon — daily-mean correlations partly address that, but
tail co-movement (all three funding rates crashing negative
together) can exceed what a full-sample Pearson shows.
Serial correlation in levels inflates effective sample size,
so no naive significance claims. One regime, in-sample.

Result: FAIL — mean pairwise hourly Pearson 0.195 (gate
>= 0.30), Spearman 0.242, over 6,808 aligned hours; BTC-ETH
0.420, BTC-HYPE 0.137, ETH-HYPE 0.029. Daily-mean mean
Pearson 0.321 (283 complete days). Basket APR 7.34%. Carry
is not single-factor hourly; HYPE diversifies. See
BACKTEST.md.
