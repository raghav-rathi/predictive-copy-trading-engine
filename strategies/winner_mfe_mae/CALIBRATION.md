# Winner MFE/MAE — Calibration

## Gate (pre-registered, before running)

Question: do the dow+hammer exits capture a real share of the
favourable excursion their trades offered, without winners first
surviving deep adverse excursions?

**PASS only if BOTH hold** under the primary maker-haircut 9bp RT
cost model (1.5bp maker fee + 3bp adverse-selection haircut per
side):

1. **Median capture ratio ≥ 0.35**, where capture = realised gross
   PnL / MFE $ per closed trade (trades with MFE $ = 0 excluded
   from the median and counted separately), AND
2. **Median winner MAE > −60bp** (winners = net PnL > 0 under the
   haircut model; MAE signed negative).

Anything else is FAIL, reported as-is. The taker 11bp model
(4.5bp fee + 1bp slippage per side) is a sensitivity read only
and cannot flip the verdict. No threshold was tuned after seeing
numbers; this gate section was written before the runner was
executed.

Result: **FAIL** — median capture ratio **−0.171** (< 0.35,
condition 1 fails) while median winner MAE **−46.4bp** (> −60bp,
condition 2 passes), haircut model; taker sensitivity identical
on both statistics. The capture failure is structural, not an
exit-timing smoking gun: win rate is 43.6%, so the median trade
is a loser and its capture is negative by construction — a
median-capture ≥ 0.35 gate over ALL trades implicitly demands a
>50% win rate this book never claimed. Conditional on winning,
median capture is 0.523. That reframing is reported as
interpretation only; the pre-registered gate stands as FAIL and
was not retuned. See BACKTEST.md.

## Method / honesty notes

- Same pooled book as `winner_coin_split`: dow+hammer signal
  frames on `data/candles/{BTC,ETH,HYPE}_1h.csv`, window
  [1773525600000, 1797170400000) (2026-03-14 22:00 → 2026-12-13
  14:00 UTC excl.), cascade_filter_v2 risk configs, warmups from
  each underlying's `risk.WARMUP`, $10k per (slug, coin) sub-book,
  `winner_placebo.placebo.combine_results` for pooled
  Sharpe/maxDD. Counted print is the winner book once; this unit
  is a diagnostic of that same trade set — never double-count.
- Per trade, walk 1h bars entry bar → exit bar inclusive.
  MFE = best bar extreme in the trade's favour vs entry (bp, $);
  MAE = worst bar extreme against it (signed ≤ 0). Capture uses
  gross PnL (exit timing), not net (cost overlay). Give-back =
  MFE − realised gross. Ever +50bp / −50bp from MFE/MAE bp.
- **1h-bar MFE/MAE is a lower bound on intrabar excursion**: the
  tick path and high/low ordering inside each hour are unobserved
  and entry/exit bars are partial, so true excursions are at
  least this large and MFE-before-MAE sequencing is unknowable
  from bars alone. Capture ratios are therefore upper bounds on
  what a tick-perfect exit could have taken.
