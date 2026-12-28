# carry_spot_leg_drag_sweep — Calibration (batch 79)

## Question
Every carry unit so far assumes a 2%/yr spot-leg drag
(borrow, spot acquisition, custody, rebalancing frictions
rolled into one number) that has never been measured. How
wrong can that assumption be before the always-on basket
carry stops clearing the ledger's 4.5% gate, and before it
stops making money at all?

## Gate (pre-registered, before running)
PASS iff basket net APR at 3%/yr spot drag — 1pp above the
assumed 2% — is still >= 4.5% (the ledger carry gate).
Breakeven drags are reported honestly either way; the
threshold is not retuned after seeing them.

## Method
$10k notional per coin ($30k basket: BTC/ETH/HYPE),
delta-neutral funding carry, always-on for the full window
t in [1773525600000, 1798466400000) (2026-03-14T22:00Z to
2026-12-28T14:00Z exclusive), one round trip (9bp
maker-haircut primary, 11bp taker column). Spot-drag sweep
[0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5]%/yr; net APR on $30k at
each. Net APR is affine in drag with slope exactly -1
(drag enters as drag x notional x years, annualised on the
same notional x years) — verified numerically from the
sweep, not just asserted. Breakeven drag where net APR =
4.5% and where net APR = 0% by linear interpolation of the
sweep (equivalently APR at zero drag minus the target);
per-coin breakeven-vs-gate drag the same way on each coin's
$10k leg. Breakevens outside the swept range are flagged as
extrapolations of the affine line, which is exact under
this accounting but says nothing about whether such drag
levels are realistic.

## Limitations
Funding-only accounting: no perp/spot basis PnL, no
liquidation or margin modelling; the drag is a single
constant APR, while real spot-leg costs (borrow spikes,
transfer/withdrawal fees, tax lots) are lumpy and
coin-specific — the per-coin breakevens bound that only
crudely. One ~9.5-month funding climate including the rich
mid-2026 regime; a thinner funding year shifts every
breakeven down 1:1 with the funding APR. Same carry book as
prior units — a cost-assumption stress test, not new
alpha, nothing double-counted.

Result: FAIL — basket net APR at 3%/yr drag 4.25% < 4.5%
(gate breakeven drag 2.75%/yr). See BACKTEST.md (gate
above was fixed first).
