# Calibration — funding_overlay_winners (batch 62)

## Question

The two registry winners (`day_of_week_effect`, `hammer`) trade
perps but their backtests ignore funding. Does the funding rate
at entry — specifically, paying funding against the position —
separate good trades from bad ones, and would skipping
expensive-funding entries have improved the book?

This is a DIAGNOSTIC on already-selected winners, not new alpha
and not a re-simulation: gated numbers are the ungated closed
trades minus the filtered ones (no re-entry into freed slots, no
equity-compounding change). It must not be double-counted as a
batch strategy result.

## Gate — pre-registered BEFORE any results were computed

Threshold fixed a priori: **skip entries where funding paid
against the position at the entry hour exceeds 0.001%/hr**
(1e-5/hr ≈ 8.76% APR paid; long & funding > +0.001%/hr, or
short & funding < -0.001%/hr).

PASS requires BOTH, combined dow+hammer book, haircut 9bp RT
cost model:

1. Gated net PnL > ungated net PnL.
2. Gated expectancy ($/trade) > ungated expectancy.

Anything else is FAIL. No threshold re-cutting after seeing the
split; per-slug / per-coin / paid-vs-received splits are
diagnosis only.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Trade extraction | winner_placebo's: same underlyings, signals, warmups, `cascade_filter_v2` haircut configs (9bp RT), `use_funding=False` | Apples-to-apples with batch 61; funding is the overlay being tested, not baked into net. |
| Window | t in [1773525600000, 1796997600000) | Batch-62 fixed window (batch 61 ended 2026-12-10). |
| Funding join | hourly rate stamped at the entry hour (`t == entry_t`), exact match, no future hours | Entry executes at that bar's open; the stamped rate is the last funding print at/before entry. A prior-hour (entry_t − 1h) sensitivity is reported in case the stamp is read as end-of-hour accrual. |
| Paid rate | `paid = +funding` for longs, `-funding` for shorts; paid > 0 means paying | Sign convention stated once, used everywhere. |
| Buckets | receiving (paid < 0), paying ≤ threshold (0 ≤ paid ≤ 1e-5), paying > threshold (filtered) | The gate only removes the third bucket. |
| Hold-funding estimate | Σ funding over (entry_t, exit_t] × entry notional, signed to the position | Supplementary only — NOT added to net PnL (that would change the winner_placebo book being diagnosed). |

## Caveats

- Selection bias carries over from batch 61: dow+hammer are the
  best of ~670 tried strategies; any split of their trades is
  in-sample description, not evidence the filter works forward.
- Dropping trades post hoc overstates a real veto: a live veto
  frees the slot for later signals and changes sizing. Only a
  re-run with the veto in the signal path (and then forward
  paper) could claim the gated numbers.
- Entry-hour funding is one print; funding over the hold can
  flip sign. The hold-funding estimate shows the scale.
- Trade counts in the filtered bucket may be small; expectancy
  differences on a handful of trades are noise until proven
  otherwise.

## Result

**FAIL** — gated expectancy $44.20 > ungated $30.92, but gated
net $8,706.76 < ungated $10,853.60 (the filter removes 154/351
trades worth +$2,146.84 in aggregate). Threshold and gate above
were not changed after seeing numbers. See BACKTEST.md.
