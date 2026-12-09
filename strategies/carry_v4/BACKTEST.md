# Carry v4 — Backtest

**Run:** 2026-12-09, `python3 -m strategies.carry_v4.run_backtest`
from the repo root.
**Data:** local funding cache `data/funding/{BTC,ETH,HYPE}_1h.csv`,
6,494 rows each, 2026-03-14 00:00 → 2026-12-09 13:00 UTC; SOL
funding fetched live from `fundingHistory` (curl transport,
1-day chunks, retries) and cached to
`strategies/carry_v4/sol_funding_1h.csv`, 2,904 rows,
2026-08-10 14:00 → 2026-12-09 13:00 UTC.
**Main window:** 2026-09-10 14:00 → 2026-12-09 14:00 UTC (90
days, 2,160 bars), with 720h of warmup before the window start
so the trailing-30d trigger is defined from the first bar.
**Falsification window:** 2026-10-09 14:00 → 2026-12-08 14:00
UTC (60 days, 1,440 bars — the v3 window).
**Costs:** honest maker model — spot maker 4.0bp + perp maker
1.5bp = 5.5bp per leg change; open/close $5.50, switch $11.00;
min hold 168h; $10,000 fixed notional per deployed coin, no
compounding.
**Trigger:** trailing-30d mean funding beyond ±25%
APR-equivalent with >80% of trailing 720h on the same side,
evaluated daily at 00:00 UTC.

## Verdict: FAIL — regime shortfall, trigger never fired

The trigger never fired on any coin in either window. The
highest trailing-30d mean funding observed anywhere is HYPE at
12.61% APR — half the 25% band. The book deployed 0 hours,
collected $0.00 in funding, paid $0.00 in fees, net $0.00.
There is no trade to score: no Sharpe, no win rate, no PF — the
experiment's outcome is the trigger table itself.

## Main window (90 days, 2026-09-10 → 2026-12-09)

| Coin | 30d-mean APR max | 30d-mean APR min | max +share | max −share | days trigger std | days trigger rev | hours deployed | funding $ | fees $ | net $ | net APR (std) | net APR (rev, upper bound) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 9.78% | 6.48% | 0.97 | 0.19 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00% | 0.00% |
| ETH | 10.19% | 3.76% | 0.96 | 0.26 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00% | 0.00% |
| HYPE | 12.61% | 8.35% | 0.94 | 0.12 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00% | 0.00% |
| SOL | 8.68% | 1.28% | 0.93 | 0.38 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00% | 0.00% |

Total: funding $0.00, fees $0.00, net $0.00, opens 0, closes 0,
switches 0, invested 0/2,160 coin-hours. Spot-free sensitivity
(perp-maker only, same events): fees $0.00, net $0.00.

## Falsification window (v3 window, 60 days, 2026-10-09 → 2026-12-08)

| Coin | 30d-mean APR max | 30d-mean APR min | max +share | max −share | days trigger std | days trigger rev | hours deployed | funding $ | fees $ | net $ | net APR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 9.78% | 6.51% | 0.97 | 0.19 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00% |
| ETH | 9.89% | 3.76% | 0.95 | 0.26 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00% |
| HYPE | 12.61% | 8.35% | 0.94 | 0.11 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00% |
| SOL | 8.68% | 1.35% | 0.93 | 0.37 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00% |

Total: funding $0.00, fees $0.00, net $0.00, opens 0, closes 0,
switches 0, invested 0/1,440 coin-hours.

The falsification check is the point: in v3's own window, where
the strict 24h-mean gate DID deploy HYPE for 338 hours and
earned 2.30% APR, the 30d-mean trigger deploys nothing. The
trigger is stricter than the regime that produced v3's (already
failing) print — it sacrifices even that small carry. The FAIL
is therefore a statement about the regime, not about gate
tuning: the mania regime the trigger is built for (a few weeks
a year, per the Dec 4 measurement) did not occur in Sep–Dec
2026 on any of the four coins.

## What the trigger table says

* **The mean leg binds, not the share leg.** Positive shares run
  0.93–0.97 — the >80% persistence leg would pass on most days.
  The 30d means peak at 12.61% (HYPE), 10.19% (ETH), 9.78%
  (BTC), 8.68% (SOL): all roughly half the 25% band, and all
  barely above the 10.95% APR interest-component baseline. The
  market spent this window resting near the structural funding
  floor.
* **SOL's negative print was a snapshot, not a regime.** The
  Nov 21 reading of −12.39% APR does not survive 30-day
  averaging: SOL's most negative trailing-30d mean in the window
  is +1.28% APR, and its max negative share is 0.38 — nowhere
  near the reverse trigger's −25% / >80% legs.
* **HYPE is the hottest coin and still 12 points short.** Its
  30d mean runs 8.35–12.61% APR across the window — consistent
  with the Dec 4 independent measurement of 8.5% — but the
  trigger needs double that.
* **No sensitivity can rescue a flat book.** With zero events,
  the spot-free repricing is vacuous ($0.00 either way). The
  honest cost model matters only once the trigger fires; in
  this window it never does.

## Data completeness

* BTC/ETH/HYPE funding: complete hourly coverage, no missing
  rows in either window (the runner raises on any missing hour
  rather than filling with zeros).
* SOL funding: 2,904 hourly rows fetched live, 2026-08-10 14:00
  → 2026-12-09 13:00 UTC, deduplicated on hour-open ms, no gaps
  in either window. Two urllib failures preceded the switch to
  the curl transport (`IncompleteRead` on 10-day chunks,
  `RemoteDisconnected` on 1-day chunks); the curl fetch
  completed without a single retry.
* Trigger stats are computed on the full frame (warmup included)
  before clipping to the window, so every daily evaluation uses
  a complete trailing 720h.

## Caveats (do not skip)

1. **A 0-trade FAIL is a design result, not a null result.** The
   trigger was specified before the run from an independent
   measurement; it was not tuned to this window. The honest
   reading is that Sep–Dec 2026 had no mania funding regime on
   these four coins — the carry thesis needs a regime filter
   that fires in ordinary markets, or a longer lookback that
   catches the mania weeks when they come.
2. **The trigger was not validated out-of-sample in a firing
   regime.** The state machine (open/hold/close/switch,
   min-hold, direction flip) is unit-tested on synthetic hot
   series (30 tests), but no live regime in 2026 exercised it
   end-to-end. Do not deploy the trigger live on the strength
   of this run.
3. **Reverse-direction APRs are upper bounds.** Spot borrow is
   unmodelled; no reverse deployment occurred, so this does not
   affect the verdict.
4. **Maker fills are assumed to succeed.** A post-only order
   that never fills is a missed deployment (no funding, no
   fee); the backtest assumes every deployment fills at maker
   on the decision bar.
