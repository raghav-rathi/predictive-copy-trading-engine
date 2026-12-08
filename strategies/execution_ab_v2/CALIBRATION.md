# Calibration — adverse-selection haircut, sensitivity, latency

## The haircut: why 3bp/side — and the batch-59 re-check

The graduation model (`maker_haircut`) charges the maker fee
(0.015%/side) plus 3bp/side of slippage, i.e. a 9bp round trip
versus 3bp for the naive maker model and 11bp for taker. The
3bp is calibrated to the best available measurement of what
informed flow costs a resting maker on Hyperliquid.

**Source 1 — Zhai (2026), unchanged anchor.** Zhai, D.,
*Public Trader Identity: Adverse Selection and Return
Predictability*, Baruch College, CUNY.
https://arxiv.org/pdf/2608.04373v2.pdf — verified from the
paper text, 2026-12-06. Reconstructs the full-depth
Hyperliquid book from 17.1 billion messages and 14.3 million
aggressive orders (July 2026, $84.3bn taker notional); wallets
scored by notional-weighted **10-second** markouts. Top
ventile ("toxic") wallets: **+3.11bp** after controls;
persistence Spearman ρ = 0.52 across adjacent 10-day windows.

**Source 2 — the repo's own measured markouts (NEW in v2).**
`strategies/markout_universe/results.json` scores ~95 wallets
(vault leaders + leaderboard) on live Hyperliquid fills, W1
2026-11-17–27 and W2 2026-11-27–12-07, at 600s / 900s /
3600s horizons. Wallets with ≥30 scored fills:

| Window | n wallets | 600s markout median | 600s markout mean | Top wallets (600s, bp) |
|---|---|---|---|---|
| W1 | 17 | +1.44bp | −0.34bp | GeorgV 11.17 (n=99), songer1993.hl 10.05 (n=741), Queen [Bee] 8.96 (n=504), LB#23 8.14 (n=9,977), V3 momentum 7.30 (n=60) |
| W2 | 36 | +2.09bp | +6.06bp | LB#4 134.22 (n=47), LB#9 60.05 (n=21,181), V3 momentum 31.83 (n=58), Apex 23.51 (n=218), LB#25 17.59 (n=1,893) |

Large-n toxic-tail readings at 600s: AIQuantPulse 5.32bp
(W1, n=2,384) / 11.53bp (W2, n=3,044); GeorgV 11.17bp /
9.44bp; Queen [Bee] 8.96bp / 5.27bp. Median wallet: +1.44bp
(W1) / +2.09bp (W2).

**Verdict: 3bp/side HOLDS.** Three strands:

1. The toxic tail's 600s markouts (5–11bp at large n) exceed
   Zhai's 10s 3.11bp, as expected — markouts grow with
   horizon for informed flow (AIQuantPulse: 5.3bp at 600s in
   W1, 11.5bp in W2; GeorgV ~9–11bp in both windows). A
   maker filled by toxic flow pays at least the 10s number
   and the drift keeps going against it.
2. The median wallet sits at only ~1.4–2.1bp at 600s, so a
   *random* maker fill costs less than 3bp. Charging 3bp/side
   assumes every fill is toxic-tail — a conservative upper
   bound, unchanged from batch 57.
3. The graduation verdicts do not depend on the calibration
   (see Sensitivity below): dow and hammer clear the haircut
   by thousands of dollars; moving the haircut 3bp → 2bp
   moves them by only ~$200–400.

**Caveats — read before citing this as a validation.**

- **Horizon mismatch.** Zhai's number is a 10-second
  markout; the repo's numbers are 600s/900s/3600s. This is a
  *consistency check*, not a direct replication: the 600s
  figures bound the 10s figure from above for informed flow
  but do not measure it. A true 10s replication needs
  fill-level timestamps against 1m candles — the markout
  scorer gate already failed on 1m retention (batch 57:
  "1m retention kills 60s"), so that replication is still
  open.
- **W2's top-decile mean (75.37bp) is not usable.** It is
  driven by small-n thin-coin outliers (LB#4: 134.22bp on 47
  fills; V3 momentum: 31.83bp on 58). The large-n readings
  (LB#9 60.05bp on 21,181 fills is the exception that looks
  real) are the ones to trust; the W1 top-5 (7–11bp) is the
  cleaner toxic-tail estimate.
- **Persistence is shaky.** Batch 58's ledger record: markout
  rank correlation 10min 0.321 / 15min 0.086 / 60min −0.136
  (n=15). Zhai's ρ = 0.52 is on a 147k-wallet academic
  reconstruction; the repo's own persistence does not
  reproduce it cleanly. The haircut does not depend on
  persistence — it prices the *average* toxic fill, not the
  identity of the wallet — but do not cite the repo's
  markouts as proof that toxic wallets stay toxic.
- The markout is measured on aggressive orders across many
  coins; applying the same 3bp to HYPE (least liquid of the
  three) is an approximation, as in batch 57.
- The haircut models adverse selection only — not queue
  position, partial fills, or non-fills.

## Sensitivity: the 2bp haircut

Every strategy is also run at 2bp/side slippage (7bp round
trip). Combined net $:

| Strategy | Haircut 3bp/side (9bp RT) | Haircut 2bp/side (7bp RT) | Δ |
|---|---|---|---|
| day_of_week_effect | +6,565.85 | +6,970.02 | +404.17 |
| hammer | +3,712.15 | +3,920.44 | +208.29 |
| pmo_price_momentum | +217.48 | +1,751.41 | +1,533.93 |

The two registry winners move by ~$200–400 and stay
comfortably green either way — their graduation does not
depend on the calibration. pmo swings by $1,534 (7× its
haircut net) and flips from breakeven to clearly green: its
verdict is entirely a calibration artifact. That is the point
of reporting the sensitivity, not hiding it — and it is why
pmo's graduation is flagged marginal in BACKTEST.md.

For reference, the full cost ladder for pmo (net $):
taker 11bp −$1,235 → haircut 9bp +$217 → sensitivity 7bp
+$1,751 → naive 3bp +$5,083. Each 2bp of round-trip cost is
worth ~$1,500 to pmo over 1,082 trades (~$1.40/trade).

## Latency method

### REST RTT — `latency.measure_once(n=20)`

20× REST POST to `https://api.hyperliquid.xyz/info` with body
`{"type": "allMids"}`. Timed with `time.perf_counter()`
around `urllib.request.urlopen`; one fresh connection per
request (urllib does not keep alive), so every sample includes
TLS + connection setup. Conservative per-request measure.
Stats: min / median / p95 / mean / max via `latency.summarize`
(p95 linear-interpolated, numpy percentile semantics).

Measured 2026-12-08, three runs of n=20 (final run in
`results.json`):

| Run | min | median | p95 | mean | max |
|---|---|---|---|---|---|
| 1 | 305.9 | 517.7 | 851.4 | 540.0 | 971.8 |
| 2 | 334.9 | 542.6 | 718.7 | 549.2 | 753.4 |
| 3 (canonical) | 286.6 | 528.9 | 681.2 | 523.4 | 771.1 |

Batch 57 (n=10, Dec 6): median 436.6 / p95 532.0; an earlier
probe the same morning read median 655.4 / p95 840.0. All
snapshots sit in the ~0.4–0.9s band. Single-day latency
numbers on this VM are noisy (routing, load, time of day);
any claim finer than "~0.4–0.9s REST RTT" would be false
precision.

### WebSocket feed latency — `latency.measure_ws` (NEW in v2)

Batch 57 deferred this for lack of a WS client. v2 ships a
stdlib-only client (`latency.WsClient`): HTTP CONNECT through
the egress proxy when `https_proxy` is set (direct egress is
blocked on this VM — a raw TLS connect to
api.hyperliquid.xyz:443 fails with `WRONG_VERSION_NUMBER`,
the endpoint answers plain HTTP without the proxy), TLS,
RFC 6455 Upgrade handshake with `Sec-WebSocket-Accept`
validation, and a frame codec (client masking, ping/pong,
fragmentation, 16/64-bit lengths). Unit-tested over
socketpair (handshake validation, fragmented + 5kB frames,
ping→pong, close). **Subscribe-only**: `allMids` + `trades`
for BTC/ETH/HYPE. No order message is ever constructed or
sent.

Measured, with `time.perf_counter()` (no clock involved):
time from subscribe to first message, and to first trade.
Measured with server timestamps: the server-timestamp vs
local-receipt delay distribution over ~60s of messages.

Three runs, 2026-12-08:

| Run | Sub→1st msg | Sub→1st trade | Msgs (ts) | Raw delay median / p95 | Skew | Corrected median / p95 | Tail >2s |
|---|---|---|---|---|---|---|---|
| probe (65s) | 177.5ms | — | 179 (169) | −492.9 / −309.3 ms | +0.468s | — | max 26.2s |
| 1 (60s) | 128.4ms | 240.8ms | 223 (214) | −460.4 / −106.9 ms | +0.602s | +142.0 / +495.5 ms | max 56.6s |
| 2 (60s) | 105.7ms | 197.5ms | 297 (288) | −479.8 / −171.6 ms | +0.185s | −294.4 / +13.9 ms | max 28.7s |
| 3 (60s, canonical) | 257.1ms | 274.3ms | 257 (248) | −350.1 / +37.7 ms | +0.843s | +493.2 / +880.9 ms | 3/248, max 21.7s |

**Reading the numbers.** The raw delay is negative because
this VM's clock lags Hyperliquid's server clock: the skew,
measured from the REST `Date` header before each run, was
+0.185s to +0.843s across runs. The skew estimate itself
wobbles because the `Date` header has 1s granularity (±0.5s)
— which is exactly why the *corrected* median swings from
−294ms to +493ms while the *raw* median stays in a tight
−350..−493ms band. The corrected median is therefore not a
measurement of the feed; it is a measurement of the clock.
The defensible claims are:

- The feed is effectively real-time: subscribe → first
  message 106–257ms, → first trade 198–274ms (clock-free),
  and the bulk of trades arrive within ~±0.5s of their server
  timestamp once clock skew is allowed for.
- The binding latency for this machine is the REST RTT
  (~0.5s median), not WS propagation.
- A ~1% tail of trades arrives seconds late (3/248 over 2s
  in the canonical run, max 21.7s; 3/101 over 2s in a 30s
  diagnostic, max 35.6s; maxima of 26–57s across runs).
  The recv loop drains continuously, so this is venue-side
  delivery lag, not a slow consumer. Irrelevant at 1h-bar
  horizons; relevant for any future copy logic that assumes
  timely trade delivery.

**`allMids` has no server timestamp.** A 30s diagnostic
capture received 3 `allMids` messages (vs 98 trades) and none
carried a `time` field — `data` is just the mids map. The
channel's delay is therefore unmeasurable from server
timestamps and is reported as `null` in `results.json`, never
as zero. (Batch 57 assumed an `allMids` time field existed;
it does not.) `allMids` also pushes far less often than
trades at this subscription — ~0.1/s vs ~3/s — so it is a
poor liveness signal on its own.

### Clock skew — `latency.measure_clock_skew`

One POST to the info endpoint; compares the response `Date`
header against local `time.time()` at the request midpoint.
Positive = server ahead. Estimates across the day: +0.185s,
+0.468s, +0.602s, +0.843s — the spread is the 1s granularity
of the header, not real clock drift. The VM clock lags the
server by roughly half a second; for any future
sub-second work the clock should be disciplined (NTP) rather
than corrected per-run from a 1s-granularity header.

## 7-day measurement plan

Extends batch 57's plan with the WS feed measurement; also
encoded in `latency.seven_day_plan()`:

- 4 runs/day of `measure_once(n=20)` + `measure_ws(60)` at
  00:00, 06:00, 12:00, 18:00 UTC, for 7 days (28 runs).
- Append each run's raw samples + `summarize()` output to a
  latency log (one JSON line per run, with UTC timestamp).
- After 7 days, report per-time-of-day median/p95 and the
  overall distribution; flag any run whose median exceeds 2×
  the day-1 median as a regime change worth investigating.
- Before the 7-day run, discipline the VM clock (NTP) so the
  skew correction stops dominating the WS delay numbers.

## What was NOT measured

- **WebSocket order-ack timing (order → acknowledgement → fill
  confirmation).** Still not measured, by design: no order is
  ever placed from this machine (paper-first; the live
  executor stays unimplemented), so there is no order to ack.
  What v2 measures instead is the WS *feed* latency. The
  ledger's guidance (use WS for orders/fills, not REST) is
  therefore still untested as an order path and remains a
  recommendation, not a measured fact.
- **Live maker fills.** No post-only order was placed. The
  haircut is a model calibrated to Zhai's markouts and
  cross-checked against the repo's measured 600s markouts,
  not a measurement of this machine's fills. Fill
  probability, queue position, partial fills and non-fill
  opportunity cost are all unmodelled.
- **A true 10-second markout replication.** The repo's
  markouts are at 600s/900s/3600s horizons; Zhai's anchor is
  10s. The horizon mismatch is the main open gap in the
  calibration (see above).
- **Funding.** OFF in all runs, as in every batch record.
  Shorts earn funding in reality; the haircut verdicts would
  soften slightly for short-heavy legs if it were on.
