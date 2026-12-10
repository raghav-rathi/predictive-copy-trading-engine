# Forward paper v3 — Calibration

## Gate (pre-registered, first)

**Harness integrity only**: (1) idempotent rerun — re-running the
same bars changes nothing, adds no fills; (2) watermark monotonic
per book; (3) no lookahead — signal posts at bar close, earliest
fill next bar, strict trade-through only. OOS PnL is **evidence
accumulation, not pass/fail** at n=1 closed trade; no PnL number
in this unit graduates or kills dow+hammer.

Result: **PASS** — in-run idempotency probe (deep-copy rerun:
changed=False, 0 bars, 0 fills) plus a CLI rerun leaving the v3
state file byte-identical (md5 unchanged) and the v2 seed file
untouched.

## What v3 is / is not

- Thin continuation: replay engine, strict fill rule and cost
  model are **imported** from `strategies.forward_paper_v2`
  (`runner_v2`, `maker_fill_v2`), not copied. v3 adds only state
  seeding (read-only from v2's `forward_week_ledger_v2.json`,
  deep copy, fill-model/schema validated) and the integrity gate.
- Same book: `day_of_week_effect` + `hammer` × BTC/ETH/HYPE,
  $10k/book, OOS from 2026-12-07T14:00:00Z, strict trade-through
  ALO (touch ≠ fill), 6-bar fill window, 9bp maker-haircut RT
  (1.5bp maker + 3bp adverse-selection haircut per side).
- Day-3 slice: bars after v2 watermark 2026-12-09T13:00:00Z
  through 2026-12-10T13:00:00Z — 24 bars/book, 144 total.
- Latency measurement: opt-in `--measure-latency`, **off by
  default** (not run in batch 61; v2's day-2 numbers stand).
- "Fills added" counts **closed** round trips (house convention).
  Entries that filled and are still open are reported as open
  positions, not fills — day 3 added 0 closed fills but opened 2
  positions. Do not read "0 fills" as "no activity".

## Limitations (inherited, unchanged)

- 1h bars: intrabar path unknown; strict trade-through is the
  conservative correction, still an approximation of queue fills.
- No partial fills, no funding payments on open perp positions,
  no liquidation modelling. Paper only; live executor unimplemented.
- Open-position MTM quoted in BACKTEST.md is mark-to-last-close
  before exit fees/haircut — not realised, not in equity.
