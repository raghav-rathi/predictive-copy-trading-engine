# Calibration — carry_deployment (batch 62)

## Question

Batch 61 (`carry_frontier`) falsified selective triggers: the
always-on benchmark (5.6–8.7% APR, upper bound) beat every
triggered cell. If carry is deployed at all, it is deployed
always-on — so this unit audits the DEPLOYMENT risk of that
always-on book instead of hunting for a better trigger: what does
it earn after honest entry/exit costs and a spot-leg drag, how bad
are negative-funding episodes, and what do basis shocks and perp
margin do to it?

## Gate — pre-registered BEFORE any results were computed

PASS requires BOTH, on the equal-weight BTC/ETH/HYPE basket
($10k total, 1/3 per coin), window
t in [1773525600000, 1796997600000):

1. Basket net APR > 4.5% after the 11bp maker round trip
   (amortised over the window) AND a 2% APR spot-leg drag.
2. Worst rolling-30d (720h) net funding > -1% of capital, where
   net = realised funding over those 720h minus the 2% spot drag
   pro-rated over 720h (entry/exit cost is amortised over the
   full window, not charged to one 30d slice).

Anything else is FAIL. Per-coin numbers, the 0%/5% drag
scenarios, basis shocks and leverage buffers are reported for
deployment sizing, not gated on.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Position | short perp + long spot, always on, collect `funding_rate[t]` hourly | The batch-61 winner by default; no trigger. |
| Window | 6,520h, 2026-03-14T22:00Z → 2026-12-11T14:00Z excl. | Batch-62 fixed window. Funding cache covers it fully (checked: 6,520 contiguous hours/coin). |
| Notional | $10k per coin; basket $10k total equal-weight | APRs are scale-free; $ figures per $10k. |
| Entry/exit cost | 11bp RT once (spot maker 4.0bp + perp maker 1.5bp per side) | carry_frontier/carry_v4 honest maker model. Amortised APR drag = 0.11% × 8760/6520. |
| Spot drag | 0% / 2% / 5% APR scenarios | Borrow/custody/opportunity cost of the spot leg is venue-dependent; bracket it, gate at 2%. |
| Negative episodes | longest r<0 streak; worst rolling 168h and 720h funding sums | The pain an always-on holder actually sits through. |
| Basis stress | perp-spot basis ±2% / ±5% on $10k | Short perp + long spot loses when perp richens vs spot. |
| Liquidation buffer | perp leverage 1x / 2x, isolated margin = notional/lev | Adverse perp move that exhausts margin, maintenance margin ignored (upper-bound buffer). |

## Upper-bound caveats (explicit)

- **Spot-leg basis is stressed, not modelled**: no spot price
  series is in the cache, so realised basis PnL over the window
  is unknown; the ±2%/±5% shocks are scenarios, not measurements.
  A 2% adverse basis move is $200 per $10k — months of carry.
- **Denominator**: gate APR is on $10k notional. Real capital is
  spot $10k + perp margin ($10k at 1x, $5k at 2x), so APR on
  total deployed capital is roughly 1/2 (1x) to 2/3 (2x) of the
  headline. Reported alongside; the gate follows the batch brief.
- Maker fills assumed at entry and exit; non-fill, queue risk,
  ADL, exchange downtime, and funding-regime change after the
  window are unmodelled.
- Isolated-margin liquidation math ignores maintenance margin and
  cross-margin offsets from the spot leg (which would help if
  both legs sit in one cross-margined account, and hurt
  operationally if they do not).
- One window, one regime: 271 days that included no funding
  mania (batch 61) and no prolonged negative-funding bear regime
  is not evidence about the next 271 days.

## Result

**PASS** — basket net APR after 2% spot drag **5.18%** (> 4.5%)
and worst rolling-30d net funding **-0.063%** of capital
(> -1%). The gate above was not changed after seeing numbers.
Pass is HYPE-dependent (BTC/ETH alone: 3.98%/3.95% at 2% drag),
falls to 2.18% at 5% drag, and is 2.59%/3.45% on total deployed
capital at 1x/2x — see BACKTEST.md for the full audit and why
basis risk, not funding sign, is the binding deployment risk.
