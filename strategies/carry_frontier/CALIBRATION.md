# Carry frontier — Calibration

## Gate (pre-registered, first)

PASS only if some grid cell clears **> 4.5% net APR on total
capital with >= 30 deployed days**. Nothing else passes — not a
high deployed-capital APR over a few days, not a near miss.

Result: **PASS, but only at the lowest threshold (5%)** — 8 of 54
cells, all thr=5%. That is a frontier/falsification result, not a
discovered trigger: at 5% the "trigger" is deployed 163–242 of
the 242 eligible days, i.e. it is near-always-on carry wearing a
trigger's clothes. Adopting 5% because it cleared in-sample
would be parameter selection on the same window (the ledger's
stop-doing list). The honest reading: **no selective trigger
(>= 10%) clears the gate in this window; plain always-on carry
does, at upper-bound accounting.**

## Grid and mechanics (fixed a priori)

| Parameter | Value | Why |
|---|---|---|
| Thresholds | trailing-30d mean funding > 5/10/15/20/25/30% APR-equiv. | Spans always-on (5%) through carry_v4's mania trigger (25%) and beyond. Strict `>`. |
| Positivity | trailing-30d positive-hour share > 50/65/80% | carry_v4 used >80%; lower legs test whether persistence was binding (it was not). Strict `>`. |
| Trailing window | 720h strictly before hour t | No lookahead: hour t's deployment cannot see hour t's funding. |
| Window | t in [1773525600000, 1796911200000), 6,496h | Batch-61 fixed window, 2026-03-14T22:00Z → 2026-12-10T14:00Z excl. |
| Warmup | first eligible hour 2026-04-13T00:00Z (5,798 eligible h) | Cache starts ~22h before window start; trailing 720h unavailable until then. Warmup counts as idle in total-capital APR. |
| Position | short perp + long spot, $10k notional, collect `funding_rate[t]` hourly | Standard carry direction only; no reverse/borrow leg. |
| Episode cost | 11bp RT per contiguous deployment episode ($11) | Honest maker-only both legs (spot 4.0bp + perp 1.5bp per side), carry_v4's model. Episode open at window end still charged its close. |
| APR denominators | deployed: deployed hours; total: full 6,496 window hours | Gate uses total — idle capital is a real cost. |

## What is NOT modelled (upper bound)

- **Spot-leg basis risk** — perp/spot divergence over the hold.
  This alone can eat weeks of funding in a dislocation.
- Maker non-fill / queue risk at episode open/close (assumed filled).
- Perp margin capital beyond the $10k notional denominator;
  counting spot $10k + perp margin would cut total-capital APR
  roughly in half at 1x, less at leverage (with liquidation risk).
- Liquidation/ADL on one leg, exchange downtime, funding-rate
  regime change after entry (the trailing trigger is backward-looking;
  deployed hours still pay when funding flips negative — included
  in the numbers, since gross is the realised signed sum).

## Interpretation guardrails

- ETH at 5%/pos>0.50 clears by 0.01 APR points (4.51% vs 4.5%):
  that is a coin flip, not headroom. ETH 5%/pos>0.80 FAILS (4.14%).
- Always-on over eligible hours beats every 5% cell on BTC/ETH
  total APR (5.85%/5.62% vs 5.19%/4.51%) and ties HYPE (the 5%
  HYPE cell IS always-on). In this window the trigger only
  subtracts. Any case for a trigger must come from drawdown /
  regime protection this scan does not measure, or out-of-sample.
- >= 15% never deploys on any coin (max trailing-30d means:
  BTC 9.80%, ETH 10.19%, HYPE 14.26%). carry_v4's 25% mania
  regime simply did not occur in 270 days.
