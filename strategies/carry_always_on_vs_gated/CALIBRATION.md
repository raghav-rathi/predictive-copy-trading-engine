# carry_always_on_vs_gated — Calibration (batch 78)

## Question
The ledger's carry family is the one surviving income
stream, and batch 77 left two candidate designs: always-on
carry, or entry gated on a smoothed funding rate. Which
earns more on the same capital, honestly costed?

## Gate (pre-registered, before running)
PASS iff always-on net APR on total capital >= 4.5% (the
ledger carry gate). Gated numbers are reported honestly
either way; thresholds are not retuned after seeing them.

## Method
$10k notional per coin ($30k basket: BTC/ETH/HYPE),
delta-neutral funding carry over window t in [1773525600000, 1798380000000)
(2026-03-14T22:00Z to 2026-12-27T14:00Z exclusive); 6,904 aligned
funding hours. Funding income = hourly rate x notional
while deployed. Spot drag 2%/yr on notional, accruing only
while deployed. Round-trip cost 9bp of notional
(maker-haircut, primary), 11bp taker sensitivity.
Always-on: deployed all 6,904h, one round trip.
Gated: enter the basket at hour t when the trailing-72h
mean basket funding over hours < t is >= 1.25e-5/hr;
minimum hold 168h; exit before hour t when held >= 168h
and the trailing mean is < 0; entry hour earns funding,
exit hour does not; a position open at window end is
closed there and charged its round trip. Reported for
both: net APR on total capital ($30k, whole window), net
APR on deployed capital-time, deployed share, round trips.

## Limitations
Funding-only accounting: no perp/spot basis PnL, no
liquidation or margin modelling, no borrow/spot-acquisition
frictions beyond the 2%/yr drag, fills assumed at notional
with the bp cost model. One ~9.5-month funding climate;
APR annualises a window that includes the rich mid-2026
funding regime the gated book mostly sat in. Same carry
book as prior units — an economics comparison, not new
alpha, nothing double-counted.

Result: PASS — always-on net APR 5.25% >= 4.5% (gated
4.30% on total capital). See BACKTEST.md (gate above was
fixed first).
