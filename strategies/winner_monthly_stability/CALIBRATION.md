# winner_monthly_stability — calibration (batch 67, pre-registered)

Question: is the pooled dow+hammer edge spread across calendar
time, or is it one lucky month carrying a flat/losing book?
Monthly stability is the coarsest honest check on regime
dependence before any forward-paper claim.

Method: pooled closed trades from day_of_week_effect + hammer on
BTC/ETH/HYPE 1h, window t in [1773525600000, 1797429600000)
(2026-03-14 22:00 UTC to 2026-12-16 14:00 UTC exclusive),
cascade_filter_v2 risk configs verbatim, use_funding=False.
Cost models: maker-haircut 9bp round trip primary (maker
0.015%/side + 0.03% adverse-selection haircut/side), taker 11bp
round trip sensitivity (0.045%/side + 0.01% slippage/side).
Partition the same pooled trades by exit month (UTC, from
exit_t; a trade belongs to the month it closed in, not the month
it opened). Per month: trades, net, gross, fees, win%, PF,
expectancy, share of total net (month net / pooled net).
Diagnostic partition only — per-month nets sum to the pooled
net and must never be added as independent capital.

Gate (fixed before running, haircut): PASS only if >=70% of
months with >=10 trades are net-positive AND no single month
(qualifying or not) contributes >50% of total net. Months below
the 10-trade floor are reported but excluded from the positive
fraction (partial first/last months, thin months); they still
count in the share leg. If pooled net <= 0 the gate fails
closed — there is no positive total to share. Taker is
sensitivity only, never the gate.

Limitations: ~9 calendar months is a small sample of regimes;
exit-month assignment can shift a long hold's PnL across a
boundary; share-of-net is unstable when pooled net is small;
months are not independent (same strategies, overlapping
positions across coins); in-sample only — passing says nothing
about forward expectancy, and the Bonferroni/selection caveats
from earlier batches stand. Paper only.
