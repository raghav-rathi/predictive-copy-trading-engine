# Calibration — carry_stress (batch 63)

## Question
Batch 62's carry_deployment basket printed 5.18% net APR after 2%
spot drag (always-on short perp + long spot, BTC/ETH/HYPE equal
weight, $10k notional). How fragile is that number? Stress it:
funding haircuts, sign-flip episodes, heavier spot drag, exit/
rotation cost shocks, and a first/second-half regime split.

## Gate — pre-registered BEFORE any results were computed
PASS requires BOTH:
1. Stressed basket APR > 0 under funding ×0.5 AND 5% spot drag
   (11bp RT once, as batch 62).
2. Unstressed replication: basket net APR at 2% drag within
   ±0.25pp of batch 62's 5.18% (same data/window ⇒ near-exact;
   tolerance only for window extension effects).
Anything else is FAIL. All other scenarios are diagnostics,
reported regardless of sign.

## Design fixed a priori
| Choice | Value | Why |
|---|---|---|
| Funding window | [1773525600000, 1796997600000) — batch-62 window, funding cache ends 2026-12-11 13:00 UTC | Stated explicitly: funding is ~1 day stale vs the Dec-12 candle window; windows are NOT silently mixed. Same window makes replication exact. |
| Book | Equal-weight basket mean funding on common timestamps, $10k, 11bp RT once | Reuse carry_deployment code (import, not copy). |
| Funding haircuts | ×0.5, ×0 (funding vanishes; drag+RT only) | Halving = regime decay; zero = floor. |
| Sign-flip episodes | (a) flip positive hours only (adverse: positives become payments, negatives unchanged); (b) flip sign inside the best rolling-30d funding window (mania-reversal episode); (c) full sign flip | (a)/(c) are bounds, (b) is the episodic case. |
| Spot drag | 2% (gate base) and 5% APR | Batch-62 scenarios. |
| Exit/rotation shocks | Extra round trips: monthly rotation (~9 extra RTs over window), weekly rotation (~39), taker-exit shock (exit leg repriced: +11bp once) — each at 11bp/RT on notional, drag 2% | Rotation is the realistic way carry books bleed fees. |
| Regime split | First vs second half of window, net APR at 2% drag, basket + per coin | Is carry front- or back-loaded? |

## Mandatory caveats
- Upper-bound accounting inherited from batch 62: spot basis PnL,
  maker non-fill, ADL, downtime unmodelled; APR on $10k notional,
  not total capital (spot + margin roughly halves it at 1x).
- Haircuts are arithmetic stresses on one realised path, not a
  forward distribution; funding regime change is the real risk
  and only the half-split speaks to it, weakly.
- HYPE dependence (batch 62) checked per coin under stress.

## What was NOT tuned
No haircut level, drag, shock size, or gate threshold chosen
after seeing results.

## Outcome (recorded after the run; gate above unchanged)
**FAIL.** Replication exact: 5.18% (+0.001pp). Stressed
(funding ×0.5 + 5% drag) basket APR -1.48% (not >0); per coin
BTC -2.08%, ETH -2.10%, HYPE -0.27%. Survives either stress
alone (×0.5 @2%: +1.52%; 5% drag unhalved: +2.18%), not both.
Weekly rotation alone: -0.54%. Half split: 3.74% → 6.33%.
