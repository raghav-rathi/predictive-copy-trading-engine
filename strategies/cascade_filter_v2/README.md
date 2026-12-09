# Cascade Filter v2 — Directional 3-Bar Stand-Aside

Batch 57's blanket 6-bar cascade stand-aside was **strategy-dependent**:
it helped `day_of_week_effect` (+$595.90) and hurt `hammer`
(−$478.05), combined +$117.86. This unit tests the mechanism the
2026-12-06 research review actually proposed — cascades as a filter
for **maker quoting**, not just entry suppression — in two parts.

## Part (a) — adverse selection avoided

For every raw entry signal of both registry winners, measure the
**6-bar post-entry markout** from the price the harness would have
filled at (next bar's open), split by whether the signal fell in a
post-cascade window. A negative mean markout on the stood-aside set
is the adverse selection standing aside avoids, in bp/trade.
`markouts.py` also splits the post-cascade signals into
**toxic** (long after a DOWN cascade / short after an UP cascade —
the entries the refined rule vetoes) vs **aligned** (cascade in the
entry's own direction — the entries the refined rule leaves alone).

## Part (b) — the refined rule

Stand aside **only 3 bars** (not 6) **and only when the cascade
bar's close is against the entry**:

- a LONG entry is vetoed only while a DOWN cascade fired within
  the last 3 signal bars (`stand_aside_dir_long`);
- a SHORT entry is vetoed only while an UP cascade fired within
  the last 3 signal bars (`stand_aside_dir_short`);
- a cascade WITH the entry is left alone — it may be momentum.

The cascade definition is unchanged from batch 57: range
`> 3 × ATR(14)` AND volume `> 2 × trailing-20-bar median` AND
`|close − open| > 1.5 × ATR(14)`; direction `= sign(close − open)`.

## Variants tested

| Variant | Rule |
|---|---|
| `none` | No filter — raw underlying entries. |
| `blanket6` | Batch-57 rule: suppress all new entries for 6 bars after any cascade, either direction. |
| `dir3` | Refined rule: 3 bars, only when the cascade is against the entry. |

Each variant runs on both registry winners under the
**maker-with-adverse-selection-haircut cost model (9bp round
trip)** as primary, with the taker model (11bp) as a sensitivity.
Exits, stops, trails, max holds, sizing and leverage are the
underlyings' own `RiskConfig`s — the only difference between
variants is the entry veto.

## Gate

Fixed before running (see `CALIBRATION.md`): the refined rule
beats **both** the blanket rule and no-filter on combined net
(`day_of_week_effect` + `hammer`) under the haircut model.

## Result (honest summary)

- **Gate: PASS on the letter, by $47.** Combined haircut net:
  `dir3` $10,275.46 vs `blanket6` $10,228.10 (+$47.36) vs `none`
  $10,167.09 (+$108.37). That is a rounding-level margin on ~337
  trades — not a finding.
- **Per strategy it splits:** on `day_of_week_effect` the blanket
  rule is still best ($7,115.57 vs dir3 $6,603.51, −$512.06);
  on `hammer` dir3 is best ($3,671.95 vs blanket6 $3,112.53,
  +$559.43). The refinement helps the reversal-pattern strategy
  and hurts the calendar strategy — the same strategy-dependence
  as batch 57, with the sign flipped per strategy.
- **Markouts support standing aside in general, not the
  directional story:** post-cascade entries average −8.4bp
  (dowe) / −22.2bp (hammer) over 6 bars vs +30.0bp / −6.1bp for
  non-post-cascade entries — standing aside does avoid adverse
  selection on average. But the toxic/aligned split does NOT
  support the hypothesis: toxic entries averaged **+26.8bp**
  (dowe, n=10) and +53.5bp (hammer, n=1), while aligned entries
  averaged +2.0bp / −97.9bp. Cascades against the entry were not
  the toxic case on this window; if anything the opposite.
- Full tables and the honest verdict in `BACKTEST.md`.

## Files

- `indicators.py` — reuses the batch-57 cascade detection;
  adds `stand_aside_dir_long` / `stand_aside_dir_short`.
- `signals.py` — `apply_overlay(df, variant)` + `add_signals(df,
  underlying=..., variant=...)`.
- `markouts.py` — `entry_markouts()` / `summarise()`: 6-bar
  post-entry markouts per signal, classified post-cascade /
  toxic / aligned.
- `risk.py` — haircut (9bp RT) and taker (11bp RT) RiskConfigs
  derived from each underlying's own config.
- `run_cascade_filter_v2.py` — markouts + variant backtests
  under both cost models, gate check, writes `results.json`.
- `test_cascade_filter_v2.py` — 21 unit tests, no network, no
  file reads.
- `BACKTEST.md` — real results. `CALIBRATION.md` — what was
  fixed a priori and what was not tuned.

## Sources

- Repo ledger research review 2026-12-06, finding #6 (repo-root
  `AGENTS.md`): "Liquidation cascades are a filter, not a signal...
  Use cascades to stand aside and pull maker quotes, never to
  enter."
- Batch-57 `strategies/cascade_standaside/` results
  (`BACKTEST.md`): dow HELPS +$595.90, hammer HURTS −$478.05.
- Albers et al., "Adverse selection in market making",
  arXiv 2502.18625 — maker fills carry negative drift; the
  haircut model books that as 0.03%/side slippage.
