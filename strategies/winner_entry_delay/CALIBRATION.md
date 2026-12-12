# Calibration — winner_entry_delay (batch 63)

## Question

The registry winners (`day_of_week_effect` + `hammer`) are scored
in every prior audit as if the entry executes at the open of the
bar immediately after the signal bar. A real follower — copy
engine, cron, or human — acts late: signal computation, polling
interval, order placement, and maker-fill wait all eat bars. If
the edge is a precise-timing artifact (e.g. it lives entirely in
the first hour after the signal), it will not survive realistic
execution lag and must not be sized. This unit shifts ONLY the
entry signals later by +1, +2, +4 bars and reruns the full book.

## Gate — pre-registered BEFORE any results were computed

PASS requires BOTH, under the primary cost model
(maker-with-adverse-selection-haircut, 9bp round trip), combined
day_of_week_effect + hammer book, +2-bar delay vs 0-delay
baseline:

1. +2-bar net ≥ 50% of baseline net (retention ≥ 0.50).
2. +2-bar net > 0 (still net-positive in absolute terms).

Anything else is FAIL. The +1 and +4 delays and the taker-cost
reruns are reported as a decay curve / sensitivity, NOT gated
on, and no other delay may be substituted after seeing numbers.
If baseline net were ≤ 0 the retention ratio would be
meaningless; that case is an automatic FAIL (nothing to retain).

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1797084000000), 2026-03-14 22:00 UTC → 2026-12-12 14:00 UTC excl. | Batch-63 fixed window; same start as batches 57–62, extended to today. |
| Cost model (primary) | maker-haircut 9bp RT (0.015% fee + 0.03% haircut per side), configs reused from `cascade_filter_v2/risk.py` | The ledger's graduation model. |
| Cost model (sensitivity) | taker 11bp RT, all delays | Reported alongside, not gated on. |
| Delays | 0 (baseline), +1, +2, +4 bars (1h each) | +2h is the pre-registered "realistic lag" point: poll + decide + place + fill. +1/+4 bracket it. |
| Mechanics | `long_entry`/`short_entry` shifted +k bars (False-filled, no wraparound); `long_exit`/`short_exit`, stops, trails, max-hold, sizing untouched; full backtest rerun per delay | Exits unchanged in logic per the brief: a late entrant still exits on the original schedule, so holds shorten and a signal-exit that fires before the delayed entry is simply missed (position then rides to stop/target/max-hold). That is the honest follower experience, not a bug. Occupancy/sizing re-compound in each rerun. |
| Sizing/ATR at delayed entry | Whatever the engine reads on the delayed signal bar (ATR of bar before delayed entry) | A late follower sizes off current volatility, not stale signal-bar ATR. |
| Metrics | Trades, win%, net, gross, fees, PF, Sharpe, maxDD, expectancy per delay (combined + per underlying); net/expectancy retention vs baseline | Retention is the gated quantity; expectancy retention guards against "retained net via more, worse trades". |

## Mandatory caveats

- Selection bias applies unchanged: the winners were picked from
  ~670 strategies on overlapping data, and batch 62's Bonferroni
  correction (p = 0.7457 at 678 trials) already killed the
  significance claim. Surviving a 2-bar delay would show the
  in-sample edge is not a one-bar timing artifact; it does NOT
  rehabilitate selection, and it is not OOS evidence.
- Delay here is deterministic and uniform. Real lag is a
  distribution (sometimes 0 bars, sometimes never filled);
  maker fills in particular are adversely selected in a way a
  pure time shift only approximates — the 9bp haircut is the
  cost-side allowance for that, the delay is the timing side.
- Delayed entries can collide with an already-open position or
  land after the exit signal; trade count will move. Retention
  is computed on the rerun book, not on a matched-trade subset,
  because the rerun is what a late follower would actually get.

## What was NOT tuned

No delay value, gate threshold, cost model, or exit treatment
was chosen after seeing results. The underlyings' indicators,
signals, risk configs, and sizing are untouched; the only
intervention is shifting entry-signal columns later.

## Outcome (recorded after the run; gate above unchanged)

**PASS.** Baseline net $10,853.60 (351 trades, expectancy
$30.92); +1 bar $10,481.87 (96.6% retention); +2 bars $8,469.62
(**78.0% retention ≥ 50%**, net-positive — both gate conditions
met); +4 bars $7,090.77 (65.3%). Taker sensitivity same shape
(+2 retention 77.2%). Decay is monotone but not cliff-like: the
in-sample edge is a multi-hour drift, not a one-bar timing
artifact. Caveats above stand: selection (batch 62 Bonferroni
p = 0.7457) is untouched by this result.
