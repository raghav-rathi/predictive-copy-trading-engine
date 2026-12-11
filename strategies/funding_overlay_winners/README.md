# funding_overlay_winners (batch 62)

Diagnostic: does funding at entry filter the two registry
winners (`day_of_week_effect`, `hammer`)? Reuses winner_placebo's
trade extraction (haircut 9bp RT, funding excluded from net),
joins the hourly funding rate stamped at each trade's entry hour,
splits expectancy by paid-vs-received, and tests the
pre-registered gated book: skip entries paying > 0.001%/hr
against the position at entry.

Gate (pre-registered, CALIBRATION.md): PASS only if gated net
AND gated expectancy both exceed ungated. **Result: FAIL** —
gated expectancy rises ($30.92 → $44.20) but gated net falls
($10,853.60 → $8,706.76) because the filter removes 154 of 351
trades that were still net-positive in aggregate (+$2,146.84).

DIAGNOSTIC ONLY: post-hoc trade dropping on already-selected
winners, no re-simulation; not double-counted as a batch result.
See BACKTEST.md.

Run: `python3 strategies/funding_overlay_winners/run_funding_overlay_winners.py`
(repo-relative paths; writes results.json). Tests:
`python3 -m unittest strategies.funding_overlay_winners.test_funding_overlay_winners`
(synthetic, no network/data). Paper only.
