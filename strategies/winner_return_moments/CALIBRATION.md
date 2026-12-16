# winner_return_moments — calibration (batch 67, pre-registered)

Question: what does the per-trade net-PnL distribution of the pooled
dow+hammer winner book actually look like — is the expectancy carried
by a positively-skewed right tail with bounded left tail, or is it a
fat-tailed / left-skewed book whose mean is fragile?

Method: pooled closed trades (haircut 9bp RT primary, taker 11bp
sensitivity; window t in [1773525600000, 1797429600000), i.e.
2026-03-14 22:00 UTC to 2026-12-16 14:00 UTC exclusive). For the
pooled net PnL per trade (USD) and, since the harness records
entry_px and qty, net bp on entry notional (net / (entry_px*qty) *
1e4): mean (expectancy), median, sample std (ddof=1), population-
moment skew (m3/m2^1.5) and excess kurtosis (m4/m2^2 - 3), quantiles
1/5/25/75/95/99 (linear interpolation), worst and best trade, win
rate, and the share of total net contributed by the top decile of
trades (largest ceil(0.1*n) trades). Same distribution split by
underlying. Diagnostic partition of the same book — never
double-counted as independent capital.

Gate (fixed before running, haircut, pooled USD net PnL): PASS only
if skew >= 0 AND excess kurtosis <= 10 AND worst trade >= -5x
expectancy. Diagnostic only; paper only.

Limitations: in-sample registry winners (selection bias stands;
Bonferroni caveat from batch 62 unchanged); trades are not iid
(overlapping holds across coins/underlyings, regime clustering), so
moments describe this sample, not a forward distribution; USD PnL
mixes position sizes (bp-on-notional view reported alongside);
funding excluded (use_funding=False, audited separately in batch 66).
