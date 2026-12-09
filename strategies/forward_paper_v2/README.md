# Forward Paper v2 — strict-fill OOS day 2 for the graduated winners

Batch 60, 2026-12-09. The daily forward run for the two graduated
registry winners — `day_of_week_effect` and `hammer` — under the
9bp maker-with-adverse-selection-haircut cost model.

## What changed from v1 (`strategies/forward_graduation`)

Exactly one rule: the fill. v1 fills a resting ALO limit on a
**touch** (`low <= limit` / `high >= limit`). v2 fills only on a
**strict trade-through** (`low < limit` / `high > limit`). A touch
proves only that the price was quoted at the limit, not that a
queued order filled — see
https://stratmill.com/blog/your-limit-order-didnt-fill/ and
`CALIBRATION.md`. Everything else (signals, risk, sizing, the
6-bar window, exit re-posting, costs) is identical, so day-2
numbers are directly comparable to v1.

## How to run it daily

From the repo root:

```bash
python3 strategies/forward_paper_v2/run_forward_v2.py \
    --as-of 2026-12-09 --measure-latency \
    --results-out strategies/forward_paper_v2/results.json
```

State lives in `forward_week_ledger_v2.json` (this package). On
first run it is **seeded** from batch 59's v1 state file
(`strategies/forward_graduation/paper_state.json`, read-only
source — never written to): each book's equity, open position,
pending orders, stats, fills, and watermark are copied verbatim,
so v2 continues exactly where v1 stopped. Re-running on the same
bars changes nothing (idempotent; verified by test and by hand).

`--measure-latency` runs the WS/REST/clock probe
(`latency.py`, stdlib-only WebSocket client — no third-party
dependency). Latency results are also kept in
`latency_report.json`.

## OOS day-2 result (2026-12-08 14:00 UTC -> 2026-12-09 13:00 UTC)

24 new bars per book, 144 bars processed, **1 fill**:

* **hammer HYPE long — CLOSED, stop loss, net −$125.72.**
  Entered Dec 8 12:00 at $59.993 (v1 fill, carried over). The
  Dec 8 15:00 bar traded to $57.842, below the $58.251 stop;
  the exit limit posted at the 15:00 close ($57.856) filled on
  the Dec 8 16:00 bar (low $57.725 < $57.856 — a strict
  trade-through). Gross −$122.68, fees $3.04, net −$125.72.
  Book equity $10,000 → $9,874.28.
* No new entries posted on day 2 in any of the 6 books.
* **0 open positions** at Dec 9 13:00 UTC.

OOS total (Dec 7 14:00 -> Dec 9 13:00): 1 fill, net −$125.72,
win rate 0%. One trade is noise, not a verdict on the edge —
**graduation HOLDS** as a process: the book stays live.

## Latency / clock (measured 2026-12-09 ~14:34 UTC)

* WS `allMids` subscribe → first message: median **264ms**
  (250/264/304ms; batch 59: 106–257ms).
* WS BTC `trades` subscribe → first trade message: median
  **302ms** (295/302/350ms) — first measurement of this; the
  closest public proxy for order-ack latency on the same
  connection an order would use. No orders were placed.
* REST RTT (`meta` POST): 3 successful samples 743/932/1,013ms;
  5 of 8 attempts failed (IncompleteRead ×4, HTTP 429 ×1) —
  the egress proxy truncates large responses intermittently,
  so the endpoint is flaky right now, not down.
* **Clock: the VM still lags the Hyperliquid server, ~0.8s
  median over 3 samples (0.44 / 0.79 / 1.23s).** Same direction
  and order of magnitude as batch 59's ~0.5s; the Date header
  has 1s resolution, so treat this as order-of-magnitude.
  A ~1s clock error matters for ALO queue timing but not for
  1h-bar paper fills.

## Files

* `maker_fill_v2.py` — strict trade-through primitives.
* `runner_v2.py` — strict ALO replay + v2 state (seed/resume).
* `latency.py` — stdlib-only WS/REST/clock measurement.
* `run_forward_v2.py` — daily CLI.
* `forward_week_ledger_v2.json` — the OOS state (seeded from v1).
* `latency_report.json` — latency + clock measurements.
* `results.json` — run summary + verdict.
* `test_forward_paper_v2.py` — 17 synthetic-data unit tests.

Paper only. Nothing here touches live execution.
