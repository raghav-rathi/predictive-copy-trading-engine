# Calibration — risk_sizing_kelly (batch 62, gate fixed BEFORE running)

## Question

The registry winners (`day_of_week_effect` + `hammer`) run in forward
paper at the harness's current size. This diagnostic asks what size
multiplier their own trade-return distribution supports: Kelly f*
(mean/variance approximation and empirical log-growth maximizer),
fractional Kelly, bootstrap growth/ruin at 0.25/0.5/1.0x current size
and at fractional Kelly, and the vol-targeted size for 10%
annualized vol. Diagnostic only — not double-counted as a strategy,
and it changes no live/paper sizing by itself.

## Gate fixed before running

**PASS (sizing recommendation viable) only if BOTH:**

- half-Kelly bootstrap ruin probability (running drawdown > 30% at
  any point in a resampled path) **< 1%**, AND
- half-Kelly bootstrap **median terminal growth > current-size
  (1.0x) median terminal growth**.

Otherwise FAIL: current size stands (or the Kelly number is not
trustworthy enough to act on). Rationale: a sizing increase that
carries >= 1% chance of a >30% drawdown over one window-length of
trades, or that does not even raise median growth, is not a
recommendation worth making.

## Design (fixed a priori)

| Parameter | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796997600000), 2026-03-14 22:00 UTC → 2026-12-11 14:00 UTC excl. | Batch-62 fixed window (batch-61 window + 1 day). |
| Books | dow + hammer × BTC/ETH/HYPE, $10k/coin book, own RiskConfigs, maker-haircut 9bp RT (1.5bp maker + 3bp haircut per side, cascade_filter_v2 configs), funding off | Same books/cost model as winner_placebo. |
| Return series | r_i = closed-trade net PnL / $10,000, pooled across all 6 books, chronological by exit time | Per-$10k-book return; size multiplier s compounds as prod(1 + s·r_i), s=1 = current size. |
| Kelly | f*_mv = mean/var; f*_emp = argmax mean log(1 + f·r), grid f in [0, min(50, 0.999/\|min r\|)] | Both reported; fractional sizes (half/quarter) taken off f*_emp. |
| Bootstrap | 5,000 seeded paths (seed 62001), resample n trades with replacement per path; sizes 0.25/0.5/1.0x, quarter/half/full Kelly | Ruin = max running DD > 30%; report median/p05/p95 terminal growth, P(terminal < start), median/p95 max DD. |
| Vol target | ann. vol at s=1 = sd(r)·sqrt(trades/year); size for 10% ann. vol = 0.10 / that | Window length in years from the ms bounds. |

## Caveats stated up front

- **In-sample, selection-biased inputs.** dow+hammer were selected
  as winners from ~650 strategies on overlapping data; their mean
  trade return is upward-biased, so every Kelly number here is an
  upper bound, not an estimate to lever into. Batch 61's placebo
  pass does not remove selection bias.
- **Sequential compounding overstates.** Trades overlap across the
  6 books; compounding them one-by-one as if a single bankroll took
  each in turn inflates growth and annualized vol vs the $60k
  combined book. Multipliers are relative to current per-book size.
- **Linear scaling assumed.** Fees scale with size, but leverage
  caps, market impact, and the harness's equity-linked sizing do
  not; large multipliers are not implementable as-is.
- Bootstrap resampling assumes iid trades; regime clustering of
  losses would raise true ruin probability above the bootstrap's.

## Verdict (after running)

**FAIL.** Half-Kelly (6.76x current size) bootstrap ruin probability
(DD > 30%) = **1.0000**, far above the < 1% gate; median terminal
growth 166.85 vs current-size 2.8131 passes the growth leg trivially
and irrelevantly. Even quarter-Kelly (3.38x) ruins in 82.84% of
paths; full Kelly median maxDD is 90.39%. The Kelly multipliers are
artefacts of an in-sample, selection-biased mean (+0.3092%/trade,
fat right tail max +11.83%) compounded sequentially — exactly the
failure mode the caveats above warned about, now quantified. No
sizing increase is recommended; if anything, current size (bootstrap
ruin 0.10%, median maxDD 12.61% sequential basis, 38.56% annualized
vol vs a 0.259x multiplier for a 10% vol target) is already hot.
