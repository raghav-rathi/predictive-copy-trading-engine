# Cross-Sectional Momentum — Calibration

Sensitivity check on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-51 window
2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC, 6,256 bars
BTC/ETH, 6,254 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 168-bar max hold). Only the formation length varies;
the 24-bar skip is fixed. The shipped config (72 bars) was
fixed from the J-T definition before any backtest was run;
the variants are diagnostic only.

## Formation-length sensitivity (skip fixed at 24 bars)

| Formation | Coin | Trades | Win% | Net $ | Sharpe | PF | Expectancy | Fees |
|---|---|---|---|---|---|---|---|---|
| 48 | BTC | 186 | 40.9% | -$2,525.25 | -3.07 | 0.57 | -$13.58 | $1,894.30 |
| 48 | ETH | 263 | 40.3% | -$2,496.61 | -2.52 | 0.67 | -$9.49 | $1,959.95 |
| 48 | HYPE | 287 | 43.6% | -$2,553.27 | -2.41 | 0.70 | -$8.90 | $1,308.55 |
| 48 | **Combined** | **736** | **41.7%** | **-$7,575.13** | **-4.89** | **0.65** | **-$10.29** | **$5,162.79** |
| 72 (shipped) | BTC | 134 | 43.3% | -$1,456.98 | -2.03 | 0.62 | -$10.87 | $1,366.00 |
| 72 (shipped) | ETH | 237 | 33.8% | -$3,045.84 | -3.18 | 0.55 | -$12.85 | $1,536.61 |
| 72 (shipped) | HYPE | 245 | 46.1% | +$119.56 | 0.19 | 1.02 | +$0.49 | $1,294.21 |
| 72 (shipped) | **Combined** | **616** | **40.7%** | **-$4,383.26** | **-2.78** | **0.75** | **-$7.12** | **$4,196.82** |
| 144 | BTC | 98 | 38.8% | -$1,123.65 | -1.59 | 0.63 | -$11.47 | $1,137.01 |
| 144 | ETH | 149 | 34.9% | -$1,211.74 | -1.42 | 0.74 | -$8.13 | $1,129.01 |
| 144 | HYPE | 123 | 43.1% | -$702.66 | -0.84 | 0.84 | -$5.71 | $618.80 |
| 144 | **Combined** | **370** | **38.6%** | **-$3,038.05** | **-2.27** | **0.75** | **-$8.21** | **$2,884.81** |

Every formation length loses. The longer formation loses
less, but almost entirely through fewer trades and lower
fees (370 trades / $2,885 fees at 144 bars vs 736 / $5,163
at 48 bars), not through a better per-trade edge:
expectancy is negative at all three lengths (-$10.29 /
-$7.12 / -$8.21) and the profit factor is flat (0.65 /
0.75 / 0.75). There is no formation length here that turns
the idea profitable, so nothing was tuned toward.

## Signal frequency (shipped config)

| Coin | long_entry bars | short_entry bars | Bars at rank 1 | Bars at rank 3 |
|---|---|---|---|---|
| BTC | 79 | 55 | 1,844 | 1,470 |
| ETH | 110 | 128 | 1,478 | 2,117 |
| HYPE | 123 | 123 | 2,838 | 2,571 |
| **Combined** | **312** | **306** | — | — |

618 entry signals vs 616 executed trades: 2 signals fired
while a position from the previous signal was still open,
so the harness skipped them. HYPE holds rank 1 for 45% of
bars — the 3-coin ranking is dominated by whichever coin
happens to be trending, and ranks persist for days at a
time, so this is a slow rotation, not a churn machine. The
losses come from the positions themselves, not from
over-trading: 448 of 616 trades (73%) exit on the rank-loss
signal, 168 on the stop, 0 on max hold.

## Spec corrections / implementation notes

- **No spec correction was needed.** The brief was
  implementable exactly as written; no parameter was changed
  for PnL reasons.
- **Clarification 1 — "becomes" and tie-breaks.** Ranks are
  computed with `method="first"` (ties broken by coin order
  BTC, ETH, HYPE). A coin whose rank equals its tie-break
  position never "becomes" that rank: e.g. if all three
  momenta are 0, the ranks are BTC 1 / ETH 2 / HYPE 3 by
  tie-break, and a later move to the same 1/2/3 assignment
  fires no entry. This is the direct reading of "rank
  differs from the prior bar's rank" and is covered by
  `test_no_entry_when_rank_unchanged`.
- **Clarification 2 — timestamp alignment.** HYPE's cache
  starts 2 bars after BTC/ETH. Ranks are computed on the
  union of timestamps (outer join on `t`), never by row
  position, so coins are always compared on the same bar.
  Covered by `test_ranks_align_by_timestamp_not_row`.
- **Clarification 3 — first valid bar counts as a change.**
  The first bar on which mom is valid (bar skip+formation)
  has no prior rank, so it counts as "becomes" — per the
  brief's "(or first valid bar)". The momentum-sign gate
  still applies, so a first-valid bar with mom exactly 0
  fires nothing.
- **Clarification 4 — exits on invalid bars are False.**
  `long_exit` / `short_exit` are False while mom_rank is NaN
  (before bar 96), rather than True by NaN comparison.
- **Deviation — 3-coin universe.** J-T ranked hundreds of
  stocks; this build ranks 3 coins because that is the
  universe the brief specifies. The ranks are correspondingly
  coarse and the result should not be read as a test of the
  J-T effect itself.

## Audit

- **Lookahead audit:** no lookahead found. mom[i] reads
  closes at i-24 and i-96 only; ranks at bar i use only mom
  values at bar i. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator and
  signal values at bar j are identical whether computed on
  the full frame or on the frame truncated at j.
- **Source check:** the formation (trailing return skipping
  the most recent period), cross-sectional ranking, and
  winner-long / loser-short construction match the cited
  J-T (1993) paper and review. The 72-bar formation / 24-bar
  skip are the brief's hourly adaptation of J-T's 3–12 month
  formation with a 1-month skip, not the paper's own
  parameters.
- **Tests:** 17/17 pass (`python3 -m unittest
  strategies.cross_sectional_momentum.test_cross_sectional_momentum`).
- **No parameter was tuned to PnL.** Formation 72, skip 24,
  and the rank-change entry rule are fixed from the brief
  before any backtest was run.
