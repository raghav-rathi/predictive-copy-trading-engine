# Maker fill simulation — Calibration

## Gate (pre-registered, before running)

Question: the primary cost model for the registry winners
(day_of_week_effect + hammer) is maker-haircut 9bp RT — it assumes
entries fill post-only (ALO). Were those fills actually available,
and does the subset that fills keep the edge, or does adverse
selection (fills happen precisely when price runs through you;
misses are the trades that ran away in your favour) eat it?

Method fixed in advance: for each baseline closed trade, place a
post-only limit at the **signal-bar close** (the bar before the
baseline entry bar; baseline entry is next-bar open). The limit
rests for **K=4 bars** starting with the entry bar. It fills only
if a bar in that window trades **strictly through** the limit
(long: bar low < limit; short: bar high > limit — a mere touch
does not fill, queue position ignored). Filled trades keep the
baseline exit, quantity and fees; gross PnL is adjusted for the
entry-price difference (limit vs baseline entry). Unfilled trades
are missed (no position, no PnL).

**PASS (maker assumption realistic) only if BOTH hold** under the
primary maker-haircut 9bp RT cost model:

1. **fill rate ≥ 60%** of baseline closed trades, AND
2. **filled-book expectancy ≥ 70% of baseline expectancy**
   (per filled trade vs per baseline trade, net USD).

Anything else is FAIL (maker assumption unrealistic / adverse
selection eats it), reported as-is. The taker 11bp model is a
sensitivity read only and cannot flip the verdict. No threshold,
K, or fill rule was tuned after seeing numbers; this file's gate
section was written before the runner was executed.

Result: **PASS** — fill rate 98.9% (347/351; 343 on the entry
bar, 4 one bar later, 0 fills after baseline exit) and filled-book
expectancy $29.67 = 95.9% of baseline $30.92, haircut model;
filled book net +$10,294.63 vs baseline +$10,853.60; taker
sensitivity agrees (95.7%). Caveat that PASS does not erase: a
limit at the signal-bar close is essentially at-the-market, so
1h strict-through fills are near-tautological and queue/partial
fills are unmodelled; all 4 missed trades were winners
(expectancy $142.12 vs $29.64 filled-at-baseline) — the
adverse-selection signature, small only because misses are rare
at this placement. See BACKTEST.md.

## Method / honesty notes

- Same pooled book as `winner_coin_split`: dow+hammer signal
  frames on `data/candles/{BTC,ETH,HYPE}_1h.csv`, window
  [1773525600000, 1797170400000) (2026-03-14 22:00 → 2026-12-13
  14:00 UTC excl.), cascade_filter_v2 risk configs, $10k per
  (slug, coin) sub-book, `winner_placebo.placebo.combine_results`
  for pooled Sharpe/maxDD.
- Filled/missed are a **partition of the same baseline trades** —
  never double-count. The filled book is not independent capital;
  sizing/compounding is inherited from the baseline run (a real
  ALO book would size differently after misses, and a miss frees
  the slot for later signals the baseline skipped — both ignored,
  so this is a fill-realism diagnostic, not a re-simulation).
- **1h granularity caveat**: within a 1h bar we cannot see queue
  position, partial fills, or whether the through-trade happened
  before/after other events in the bar. Strict-through on 1h
  OHLC is a coarse proxy: it overstates fills when the bar's
  extreme printed before the order could rest (entry bar) and
  understates them when price crossed the limit intrabar without
  the hourly low/high recording a strict through... in fact the
  hourly low/high *is* the extreme, so any intrabar cross is
  recorded; the main optimism is queue/partial-fill blindness and
  assuming the full baseline quantity fills at the limit.
- Exit leg is kept at baseline (taker-style exit, baseline fees):
  only the entry leg is tested for maker realism. A maker exit
  would face its own fill problem, untested here.
- Fills that occur after the baseline exit bar are counted and
  reported separately; per the pre-registered method they still
  count as filled with the baseline exit (a real book could not
  exit before entering — if that count is material it weakens a
  PASS and is named in BACKTEST.md).
- In-sample diagnostic on selection-biased winners (selection
  correction already failed, batch 62): a PASS means "the maker
  cost assumption is not obviously fantasy", not "edge confirmed".
