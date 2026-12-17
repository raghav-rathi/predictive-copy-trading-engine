# dow_hammer_daily_correlation — Calibration (batch 68)

## Question
Batch 67 showed dow and hammer entry signals essentially never
coincide (0.27%). Do their *realised daily PnLs* diversify each
other, or do both books make/lose money on the same days (common
crypto beta at exit)? This decides whether pooling them is
diversification or just adding correlated bets.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) |Pearson rho| of daily realised net PnL
(zero-filled union calendar, exit-date UTC) <= 0.30;
(2) at least 30 days where both books realised non-zero net
(enough overlap for the correlation to mean anything).

## Method
Per underlying, sum closed-trade net PnL by exit date (UTC).
Union calendar zero-filled. Pearson + Spearman on all days and
on both-active days only; daily vol of each book vs the pooled
book; diversification ratio = (sd_dow + sd_hammer) / sd_pooled.
Diagnostic on the same pooled trades — never double-counted.
Taker sensitivity reported, gate on haircut.

## Limitations
Realised-PnL timing is exit-driven: dow exits cluster on
signal flips, so zero-filled days partly reflect calendar
structure, not independence. Both-active subset is the honest
check; it is reported alongside, not gated, to avoid moving
the goalposts after seeing it.

Result: **PASS** — Pearson +0.114, both-active days 36,
diversification ratio 1.31; both-active Pearson +0.321 caveat.
See BACKTEST.md.
