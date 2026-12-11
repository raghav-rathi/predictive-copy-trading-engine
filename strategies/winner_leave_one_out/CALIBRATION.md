# Calibration — winner_leave_one_out (batch 62)

## Question

Batch 61 showed the combined winners' timing is not
indistinguishable from luck within-sample. Concentration is the
cheapest remaining way that result could still be fragile: if the
net is one coin, one weekday, one month, or ten trades, the
forward-paper book is a concentrated bet, not a broad edge. This
unit audits that. It is a diagnostic, not new alpha, and it must
not be double-counted alongside the baseline book — every number
below is a re-slice of the same pooled trades.

## Gate — pre-registered BEFORE any results were computed

PASS requires BOTH, under the primary cost model
(maker-with-adverse-selection-haircut, 9bp round trip), on the
pooled day_of_week_effect + hammer closed trades:

1. No single exclusion — leave-one-coin-out,
   leave-one-weekday-out (entry weekday), or leave-one-month-out
   (entry month) — flips combined net negative (kept net ≤ $0
   counts as flipped).
2. The top-10 trades account for < 50% of combined net.

Anything else is FAIL. No partial credit, no re-cutting the gate
after seeing the numbers. Top-5 share and the contribution tables
are reported for diagnosis; the gate is on the combined book,
because the combined book is what forward paper is running.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796997600000), 2026-03-14 22:00 UTC → 2026-12-11 14:00 UTC excl. | Batch-62 fixed window; same start as batches 57–61, extended to today. |
| Cost model (primary) | maker-haircut 9bp RT (0.015% fee + 0.03% haircut per side), configs reused from `cascade_filter_v2/risk.py` | The ledger's graduation model. |
| Cost model (sensitivity) | taker 11bp RT, baseline book only | Reported alongside, not gated on; slices are haircut-only to avoid multiplying diagnostics. |
| Entry weekday/month | UTC weekday/month of `entry_t`, the execution bar's open | The weekday the position was actually opened. Signal-bar weekday would differ by the 1-bar execution lag near midnight; execution time is the honest label. |
| Exclusion mechanics | Arithmetic removal from the pooled closed-trade set; no rerun, no replacement trades, no re-sizing | A rerun would answer a different question ("what if the strategy never traded Mondays, with compounding") and would let occupancy effects smuggle in new trades. The audit question is purely: how much of THIS net sits in each bucket? For coins, arithmetic = rerun anyway (independent $10k books). |
| Top-k | k largest net PnLs (k = 5, 10), share = sum(top-k) / combined net | Share can exceed 100% if the rest net-loses; reported as-is. |
| Slice metrics | Trades, win%, net, gross, fees, PF, expectancy; no Sharpe/maxDD on slices | A diagnostic slice has no equity curve. Sharpe/maxDD belong to the real combined book only. |

## Mandatory caveat: selection bias

Unchanged from batch 61: the two winners were selected as the
best of ~670 strategies on overlapping data. A broad-based PASS
here removes one fragility (concentration); it does not correct
for the search that found them, and the OOS forward record
remains the real test. A FAIL is informative immediately: it
names the bucket the whole thesis is riding on.

## What was NOT tuned

No bucket definition, cost model, or gate threshold was chosen
after seeing results. The underlyings' entries, exits, risk
configs, and sizing are untouched; the only operation is removing
labelled subsets from the pooled closed trades.

## Outcome (recorded after the run; gate above unchanged)

**FAIL.** Condition 1 passed — no single coin/weekday/month
exclusion flips combined net negative (worst kept net +$4,391.02
minus Thu; +$4,434.25 minus ETH). Condition 2 failed — top-10
trades carry 59.0% of combined net ($6,404.71 of $10,853.60),
above the 50% bar. Bucket breadth is real; trade-level
concentration is the fragility. Full tables in BACKTEST.md.
