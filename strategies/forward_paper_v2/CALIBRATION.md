# CALIBRATION — forward_paper_v2

## Cost model

Maker with adverse-selection haircut, identical to v1 and to the
batch-57 graduation rule: 0.015% maker fee + 0.03% haircut per
side = **9bp round trip**. Fees are charged on entry notional +
exit notional, same formula as the house harness. The day-2 fill
paid $3.04 in fees on $6,765 of notional — 4.5bp per side, as
modelled.

## Fill model (the v2 change)

* Entry: a signal on bar `i` posts a limit at `close[i]`; it
  fills only if some bar in `i+1 .. i+6` trades **strictly
  through** the limit (long: `low < limit`; short:
  `high > limit`), at the limit price. No fill in 6 bars -> the
  order is cancelled and the signal is consumed.
* Exit: a stop / target / trail / max-hold / signal exit
  detected at bar `i`'s close posts a limit at `close[i]` with
  the same 6-bar window and the same strict rule. A cancelled
  exit is re-posted at the next bar's close (the exit stays
  latched) until it fills. The fill price is the limit, so a
  stop exit in a fast move fills worse than the stop: that
  slippage is the honest cost of refusing to cross the spread.
* Exit triggers are unchanged from v1: the stop fires when a
  bar's range reaches the stop (`low <= stop` long), i.e. the
  *trigger* still uses a touch — only the *fill* of the posted
  limit is strict. The trigger is a market fact (the stop price
  traded); the fill is a queue question.

Why strict: a 1h bar whose low equals the limit proves the price
was quoted there, not that our order — sitting behind a queue
at that price — filled. Backtests that fill on a touch
systematically overstate maker fill rates (see the stratmill
note in `maker_fill_v2.py`). The strict rule is the
conservative correction; it can only reduce fills versus v1,
never invent them.

## What is NOT modelled (same as v1)

* Queue position: a real post-only order behind a large queue
  at the same price may not fill even when the price trades
  through. The 3bp/side haircut compensates for adverse
  selection, not for queue effects.
* No partial fills: the whole order fills at the first
  trade-through bar, or never.
* Funding is OFF (same as every batch record).
* The clock lag (~0.8s, see `latency_report.json`) is not
  modelled in fills; at 1h-bar resolution it is immaterial.

## State and idempotency

* `forward_week_ledger_v2.json` is seeded from batch 59's v1
  state (`strategies/forward_graduation/paper_state.json`,
  read-only). The seed copies equity, open position, pending
  orders, stats, fills, and the watermark
  (`last_processed_t` = 2026-12-08T13:00:00Z) verbatim.
* Each run processes only bars newer than the watermark and
  records `changed: false` (state not rewritten) when there
  are none. Verified: a second run on 2026-12-09 reported
  "no new bars — state unchanged".
* Bar indices stored in the state are re-derived from
  timestamps against the current candle frame, so a cache
  rebuild can never silently shift a position.

## Latency measurement notes

* WS client is stdlib-only (`socket` + `ssl`); it CONNECTs
  through the egress proxy in `HTTPS_PROXY` when set (direct
  sockets get a plain-HTTP answer and TLS fails). Proxy
  credentials are never logged.
* REST `meta` POSTs failed 5/8 attempts during this run
  (IncompleteRead at varying byte counts, one HTTP 429):
  the egress proxy truncates large (~17KB) responses
  intermittently. Retries (2s/4s backoff, 3 attempts) are
  built into `rest_rtt`; a failed measurement is reported
  with an error string, never raised.
* Clock offset comes from the HTTP `Date` header (1s
  resolution) corrected by half the RTT. Three successful
  samples: 0.44 / 0.79 / 1.23s — median ~0.8s, server ahead.
  Order-of-magnitude, not precise.
* `time-to-first-trade-message` is a proxy, not an order ack:
  no orders were placed. It measures the same WS connection
  an order would use, from subscribe send to the first data
  message on the trades channel.
