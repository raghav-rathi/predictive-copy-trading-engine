# dow_hammer_allocation — calibration (batch 66, pre-registered)

Question: the pooled book allocates capital 50/50 between the two
registry winners (day_of_week_effect $30k / hammer $30k across
3 coins each). Would a different split improve return per unit of
drawdown, or is 50/50 already near the frontier?

Method: pooled closed trades (haircut 9bp RT primary, taker 11bp
sensitivity; window t in [1773525600000, 1797343200000)). Fixed
dow/hammer weights 25/75, 50/50 (baseline), 75/25, 100/0, 0/100,
plus inverse-volatility weights from each underlying's in-sample
trade-net-PnL stdev (labelled in-sample; informational only, NOT
part of the gate, since its weights are fit on the same trades).
Each underlying's trade PnLs (net, gross, fees) scale linearly by
weight/0.5 — linearity assumption stated: no market impact, no
equity-feedback/compounding change, fees scale with size. Report
net, PF, expectancy/trade, exit-order maxDD on the $60k base,
net/maxDD, and a trade-level Sharpe-ish (mean/std of scaled trade
PnL x sqrt(trades/year over the exit span)).

Gate (fixed before running, haircut, fixed grid only): PASS only
if some non-50/50 fixed allocation raises net/maxDD by >= 15%
vs the 50/50 baseline WITHOUT cutting net by more than 10%.
Diagnostic only; a PASS is an in-sample allocation hint, not a
sizing instruction.
