# Calibration — volatility_regime_gate (batch 62)

## Question

The winners' stops and sizing are already ATR-scaled, but their
entries are regime-blind. If the edge lives in one volatility
regime, gating the other regime out should raise expectancy
without gutting the book; if the edge is regime-uniform, the gate
just throws trades away. This unit tests that — in the low-vol
direction only, fixed in advance. It is a conditional audit of
existing winners, not a new strategy, and the diagnostic split
must not be double-counted alongside either book.

## Gate — pre-registered BEFORE any results were computed

PASS requires ALL THREE, under the primary cost model
(maker-with-adverse-selection-haircut, 9bp round trip), combined
day_of_week_effect + hammer book, gated (low-vol-only) vs ungated:

1. Gated expectancy > ungated expectancy.
2. Gated net ≥ 50% of ungated net.
3. Gated trades ≥ 40% of ungated trades.

Anything else is FAIL. In particular, if high-vol entries turn
out to carry the better expectancy, that is reported two-sided
and honestly as the finding — the gate direction is NOT flipped
after seeing numbers (a high-vol gate would be a new
pre-registration, and would need OOS data to mean anything).

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796997600000), 2026-03-14 22:00 UTC → 2026-12-11 14:00 UTC excl. | Batch-62 fixed window; same start as batches 57–61, extended to today. |
| Cost model (primary) | maker-haircut 9bp RT (0.015% fee + 0.03% haircut per side), configs reused from `cascade_filter_v2/risk.py` | The ledger's graduation model. |
| Cost model (sensitivity) | taker 11bp RT, both books | Reported alongside, not gated on. |
| Regime variable | ATR%(14) = Wilder ATR(14)/close × 100, per coin | Scale-free across BTC/ETH/HYPE price levels; 14 matches the underlyings' own ATR window. |
| Threshold | Per-coin EXPANDING median of ATR%(14), min_periods = 14; low = ATR% ≤ median | Expanding = causal: bar i's threshold uses bars ≤ i only. A full-sample median would be lookahead. No percentile tuning: the median split is the pre-registered cut. |
| Regime timing | Read on the signal bar (last completed bar before entry executes at next open) | The entry bar's own close is unknowable at entry; using it would be lookahead. Signal-bar regime is what a live gate could actually condition on. |
| Gate mechanics | Entry signals masked out on high-vol signal bars; exits, stops, trails, sizing untouched; full backtest rerun | Occupancy/sizing re-compound honestly. The gated book is therefore not just the low-vol subset of ungated trades — both views are reported and labelled. |
| Warmup | Bars with undefined ATR%/median are not low-vol (gate stands aside) | Unclassified ≠ quiet. Both underlyings' warmups (30/60) exceed the 14-bar ATR warmup, so this binds negligibly. |
| Split metrics | Trades, win%, net, gross, fees, PF, expectancy per bucket; Sharpe/maxDD only on the real gated/ungated books | A diagnostic slice has no equity curve. |

## Mandatory caveats

- Selection bias (batch 61) applies unchanged: the winners were
  picked from ~670 strategies on overlapping data. A regime
  effect found on the same data is a hypothesis for forward
  paper, not a proven improvement; the gate thresholds (≥50%
  net, ≥40% trades) exist to stop a tiny, overfit subset from
  "passing" on expectancy alone.
- The expanding median starts from a 14-bar history, so early
  classifications are noisy; that is the price of causality and
  is stated, not smoothed over with a longer tuned warmup.
- ATR% regimes correlate across coins in market-wide stress, so
  the gate will tend to stand the whole book aside at once;
  trade retention is reported on the combined book for exactly
  that reason.

## What was NOT tuned

No ATR window, percentile, regime direction, cost model, or gate
threshold was chosen after seeing results. The underlyings'
entries, exits, risk configs, and sizing are untouched; the only
intervention is masking entry signals by the causal regime label.

## Outcome (recorded after the run; gate above unchanged)

**PASS.** Gated expectancy $35.45 > ungated $30.92; net
retention 70.2% (≥ 50%); trade retention 61.3% (≥ 40%).
Diagnostic split agrees with the pre-registered direction:
low-vol entries $37.28/trade (PF 1.82, 212 trades) vs high-vol
$21.23/trade (PF 1.39, 139 trades) — high-vol is worse, not
better, so no two-sided reversal to report. Caveats in
BACKTEST.md stand: gated net and Sharpe are lower than ungated,
and the split is in-sample on selection-overlapping data.
