# Calibration — adverse-selection haircut, sensitivity, latency

## The haircut: why 3bp/side

The graduation model (`maker_haircut`) charges the maker fee
(0.015%/side) plus 3bp/side of slippage, i.e. a 9bp round trip
versus 3bp for the naive maker model and 11bp for taker. The
3bp is not a round number picked for comfort; it is calibrated
to the best available measurement of what informed flow costs
a resting maker on Hyperliquid.

**Source.** Zhai, D. (2026), *Public Trader Identity: Adverse
Selection and Return Predictability*, Baruch College, CUNY.
https://arxiv.org/pdf/2608.04373v2.pdf — verified from the
paper text, 2026-12-06.

The paper reconstructs the full-depth Hyperliquid limit order
book from 17.1 billion messages and 14.3 million aggressive
orders by 147,113 wallets (July 2026, $84.3bn taker notional),
and scores each wallet by the notional-weighted 10-second
markout of its aggressive orders over 10 days. Findings used
here:

- **Persistence:** wallets ranked by 10s markouts retain
  that ordering across adjacent 10-day windows, Spearman
  rank correlation **0.52**. Informativeness is a persistent
  wallet attribute, not noise.
- **Concentration:** after adjusting for market, time, order
  size, volatility and spread, markouts are flat through the
  fifteenth ventile and rise to **3.11bp in the top ventile**
  — the "toxic" tail. The average wallet is ~free to trade
  against; the toxic tail is not.
- **Replication:** the prediction result recurs on an
  independently collected December 2025 sample (Appendix C),
  so the effect is not a one-month artifact.

**Mapping to the haircut.** A maker resting at the touch is
filled by whoever crosses the spread. If the fill comes from
an average wallet, adverse selection is ~0; if it comes from
a top-ventile wallet, the price moves ~3.1bp against the
maker within 10 seconds. A 1h-bar strategy posting maker
orders cannot know which it is getting, and its fills will
be a mix — skewed toward the toxic tail, because toxic flow
is exactly the flow that aggressively takes resting
liquidity. Charging 3bp/side (≈ the top-ventile markout)
is therefore a **conservative upper-bound haircut**: it
assumes every fill is adversely selected at the toxic-tail
rate. The true expected haircut for a random maker fill is
lower (most flow is non-toxic), so a strategy that survives
the 3bp haircut has margin; a strategy that only survives
the naive model does not.

**Why 10 seconds is the right horizon.** The markout is
measured 10s after the aggressive order. Our strategies hold
24–120 bars (1–5 days); the adverse-selection loss is
realised in the first seconds after the fill (the price
moves away and does not come back on that horizon), so the
10s markout is the relevant cost to a maker, not a
long-horizon drift.

**Caveats on the calibration.**

- Zhai's sample is July 2026 (plus a December 2025
  replication); the backtest window is Mar–Dec 2026. The
  3.11bp figure is treated as a structural property of the
  venue, not a month-specific number — but it is still one
  paper's estimate, and the toxic share of flow varies by
  coin and regime (HYPE, the least liquid of the three, is
  the most likely to differ).
- The markout is measured on aggressive orders in BTC/ETH/
  SOL-led markets; applying the same 3bp to HYPE is an
  approximation.
- The haircut models adverse selection only. It does not
  model queue position, partial fills, or non-fills — a
  post-only order that never fills costs an opportunity, not
  a fee, and that cost is unmodelled here (see BACKTEST.md
  Limitations).

## Sensitivity: the 2bp haircut

Because the verdict must not hinge on one calibration choice,
every strategy is also run at 2bp/side slippage (7bp round
trip). Results (combined net $):

| Strategy | Haircut 3bp/side (9bp RT) | Haircut 2bp/side (7bp RT) | Δ |
|---|---|---|---|
| day_of_week_effect | +6,667.42 | +7,070.27 | +402.85 |
| hammer | +3,712.15 | +3,920.44 | +208.29 |
| pmo_price_momentum | +42.86 | +1,565.67 | +1,522.81 |

The two registry winners move by ~$200–400 and stay
comfortably green either way — their graduation does not
depend on the calibration. pmo swings by $1,523 (36× its
haircut net) and flips from breakeven to clearly green:
its verdict is entirely a calibration artifact. That is the
point of reporting the sensitivity, not hiding it — and it
is why pmo's graduation is flagged marginal in BACKTEST.md.

For reference, the full cost ladder for pmo (net $):
taker 11bp −$1,399 → haircut 9bp +$43 → sensitivity 7bp
+$1,566 → naive 3bp +$4,873. Each 2bp of round-trip cost is
worth ~$1,500 to pmo over 1,075 trades (~$1.40/trade).

## Latency method

`latency.measure_once(n=10)`:

- 10× REST POST to `https://api.hyperliquid.xyz/info` with
  body `{"type": "allMids"}` — a small unauthenticated read,
  the same endpoint family the paper-copy tracker polls.
- Timed with `time.perf_counter()` around
  `urllib.request.urlopen`; one fresh connection per request
  (urllib does not keep alive), so every sample includes
  TLS + connection setup. Conservative per-request measure.
- Stats: min / median / p95 / mean / max via
  `latency.summarize` (p95 linear-interpolated, numpy
  percentile semantics).

Measured 2026-12-06 (runner's run): min 363.8, median 436.6,
p95 532.0, mean 443.4, max 583.4 ms. An earlier probe the
same morning read median 655.4 / p95 840.0 ms — same method,
~50% slower. Two 10-sample snapshots disagreeing by that
much is itself a finding: single-day latency numbers on this
VM are noisy (routing, load, time of day), and any claim
finer than "~0.4–0.9s REST RTT" would be false precision.

Implication (unchanged from the ledger): this machine cannot
win millisecond races, and nothing in this batch needs it to
— 1h bars, holds of 24–120 bars. REST latency matters only
for fill confirmation and order placement at bar boundaries,
where sub-second RTT is ample.

## 7-day measurement plan

No standalone script is shipped for this (out of scope for
the unit); the plan is a cron-style schedule, also encoded
in `latency.seven_day_plan()`:

- 4 runs/day of `measure_once(n=10)` at 00:00, 06:00, 12:00,
  18:00 UTC, for 7 days (28 runs, 280 samples).
- Append each run's raw samples + `summarize()` output to a
  latency log (one JSON line per run, with UTC timestamp).
- After 7 days, report per-time-of-day median/p95 and the
  overall distribution; flag any run whose median exceeds 2×
  the day-1 median as a regime change worth investigating.
- Re-run the WS-vs-REST ack comparison once a stdlib WS
  client (or an approved dependency) exists; until then the
  REST RTT is the only latency number this machine can quote.

## What was NOT measured

- **WebSocket ack timing (order → acknowledgement → fill
  confirmation).** Deferred, explicitly. There is no
  websocket-client dependency in this environment, and a
  hand-rolled stdlib WS client needs a correct handshake
  (HTTP Upgrade + `Sec-WebSocket-Accept` validation) plus a
  frame codec (masking, ping/pong, fragmentation, control
  frames) against `wss://api.hyperliquid.xyz/ws`. Building
  that inside this unit would produce numbers no one should
  trust — a half-correct client measures its own bugs, not
  the venue. `latency.websocket_ack_timing()` returns
  `{"measured": False, "reason": ...}` so the gap is visible
  in code and in the runner output, not silently absent.
  The ledger's guidance (use WS for orders/fills, not REST)
  is therefore untested by this batch and remains a
  recommendation, not a measured fact.
- **Live maker fills.** No post-only order was placed. The
  haircut is a model calibrated to Zhai's markouts, not a
  measurement of this machine's fills. Fill probability,
  queue position, partial fills and non-fill opportunity
  cost are all unmodelled.
- **Funding.** OFF in all runs, as in every batch record.
  Shorts earn funding in reality; the haircut verdicts would
  soften slightly for short-heavy legs if it were on.
