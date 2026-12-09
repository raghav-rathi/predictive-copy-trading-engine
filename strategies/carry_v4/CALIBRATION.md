# Carry v4 — Calibration

Every threshold, why it is what it is, and what is NOT modelled.
All values were fixed a priori from the Dec 4, 2026 measurement
and the ledger experiment spec — none were tuned to this window's
PnL. The trigger never fired, so no threshold was anywhere near
a decision boundary in this run.

## Thresholds

| Parameter | Value | Why |
|---|---|---|
| Trigger: trailing-30d mean funding | beyond ±25% APR-equivalent (2.8539e-05/hr) | The Dec 4, 2026 measurement (lzwjava.com): HYPE 30d mean 8.5% → net 6.2% maker-only; the trigger that flips the trade is "30-day mean funding > 25% with > 80% of hours positive" (mania/cascade regimes, a few weeks a year). 25% is the measurement's number, not a fitted one. |
| Trigger: same-side share | > 80% of trailing 720h | Persistence leg of the same measurement: a hot mean driven by a few spike hours (low share) is a cascade, not a regime. |
| Trigger window | 720h (30 days) | The measurement's window. Long enough that a 25% mean is a regime, not a spike. |
| Trigger evaluation | daily, at the 00:00 UTC bar | Task spec. A regime trigger does not need hourly re-evaluation; daily keeps deployments to at most one decision per day per coin and matches the mania-regime framing. |
| Universe | BTC / ETH / HYPE / SOL | Task spec. SOL is the fourth coin because it was the negative-funding case in the Nov 21 snapshot (−12.39% APR) — the scan must handle both directions. |
| Minimum hold | 168h (7 days) | Ledger exp. #1 spec, unchanged from v2/v3. Keeps the maker execution honest: a carry that churns daily pays taker costs in practice. Also matches the research review's "~7-day hold" for funding carry. |
| Spot maker fee | 4.0bp (0.00040) | Live Nov 21, 2026 snapshot (hyperliquidguide.com): spot maker 4.0bp vs perp maker 1.5bp. NEW in v4 — v2/v3 modelled only the perp leg, so their APRs were upper bounds. |
| Perp maker fee | 1.5bp (0.00015) | Hyperliquid base perp maker fee; same snapshot. |
| Leg-change cost | 5.5bp (0.00055) | Spot maker + perp maker per leg change (one open or one close = both legs change once). Open/close $5.50, switch $11.00, round trip 11bp. |
| IOC/taker fallback | 0% (none) | A maker order that does not fill is a missed deployment, not a taker fill. v3's 20% fallback was an assumption; v4 removes it and flags the missed-fill risk as a caveat instead. |
| Direction-flip bar | replacement expected APR beats incumbent by > 11.47 APR points (2× switch cost) | Same construction as v3 (switch $11.00 over a 168h hold on $10k = 5.74% APR drag; bar is 2×). In practice unreachable as a binding constraint: once the opposite trigger is on, the APR gap is 2 × \|mean\| ≥ 50 points. |
| Notional | $10,000 fixed per deployed coin, no compounding | Same as v2/v3. APR = net/$10k annualised over window hours, per coin. |
| Gate (ledger exp. #1) | Any coin clears 4.5% net APR after ALL modelled costs, standard direction only | Result: FAIL — 0 deployments. Reverse-direction APR is an upper bound (spot borrow unmodelled) and never gate-eligible. |

## Cost impact of the spot leg

The spot-free sensitivity (perp-maker only, $1.50 open/close)
re-prices the same events: in this run there are no events, so
both models print $0.00 and the sensitivity is vacuous. The
spot leg's cost is still the load-bearing number for any future
deployment: the spot leg is $8.00 of the $11.00 round trip
(73%) — ignoring it understates the round-trip cost by ~2.7×
($11.00 honest vs $3.00 perp-only). At the Dec 4 HYPE
measurement (8.5% 30d mean), a 30-day deployment collects
~$69.86 in funding per $10k (8.5% × 720/8760 × $10,000); the
honest round trip takes $11.00 of that, the perp-only model
only $3.00.

## What the trigger saw (90-day window)

| Coin | 30d-mean APR max | 30d-mean APR min | max +share | max −share | trigger days (std / rev) |
|---|---|---|---|---|---|
| BTC | 9.78% | 6.48% | 0.97 | 0.19 | 0 / 0 |
| ETH | 10.19% | 3.76% | 0.96 | 0.26 | 0 / 0 |
| HYPE | 12.61% | 8.35% | 0.94 | 0.12 | 0 / 0 |
| SOL | 8.68% | 1.28% | 0.93 | 0.38 | 0 / 0 |

The binding leg is the MEAN, not the share: positive shares run
0.93–0.97 (the >80% leg would pass on most days), but the
30d means peak at 12.61% — half the 25% band. SOL's most
negative 30d mean is +1.28% APR (its Nov 21 −12.39% APR reading
was a point-in-time snapshot, not a 30-day mean), so the reverse
trigger never came close either.

## What is NOT modelled (upper-bound caveats)

- Reverse-direction spot borrow: shorting spot requires borrow,
  whose cost is not modelled. Reverse APRs are upper bounds and
  never gate-eligible. No reverse deployment occurred, so this
  does not affect the verdict.
- Maker fill success is assumed: a post-only order that never
  fills is a missed deployment (no funding, no fee). The run
  assumes every deployment fills at maker on the decision bar.
- Basis risk (perp vs spot divergence), liquidation/ADL risk on
  one leg, and exchange downtime are not modelled.
- Predicted-funding agreement is not used: there is no
  historical predicted-funding series, and the trigger is a
  realised-funding regime test.
- Funding rates are taken as the hourly `fundingHistory` rate;
  the 8-hour funding interval convention (rate × 8 per payment
  on some venues) does not apply — Hyperliquid pays hourly.

## Transport note (fetch robustness)

`fundingHistory` via urllib drops responses mid-read on this VM
(`IncompleteRead` on 10-day chunks, `RemoteDisconnected` on
1-day chunks, both 2026-12-09); curl fetches the same ranges
cleanly. `funding.py` therefore posts via curl with 3 attempts
and backoff, in 1-day chunks. The same failure mode killed the
first fade_v4 attempt (leaderboard dump, ~39MB; 15m
candleSnapshot, ~700KB) — see fade_v4's `post_info_curl`.
