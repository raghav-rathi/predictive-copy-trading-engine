# carry_breakeven_drag — Calibration (batch 68)

## Question
Batches 62/66 priced always-on carry at fixed spot drags
(2%/5%). The decision-relevant number is the inverse: how much
spot-leg drag (basis bleed, borrow, downtime) can the carry
absorb before it stops clearing the ledger's 4.5% net-APR
deployment gate — and before it loses money at all?

## Gate (pre-registered, before running)
PASS iff BOTH: (1) equal-weight basket drag-at-4.5%-APR >= 2%
APR (clears the deployment gate after the standard 2% drag);
(2) every coin's zero-breakeven drag > 0% (no coin is
carry-negative before any drag).

## Method
carry_deployment accounting: collect hourly funding on
short-perp/long-spot, 11bp maker round trip once, window
[1773525600000, 1797516000000). Net APR(drag) is affine in
drag, so breakevens are exact: drag*(target) = gross APR -
round-trip APR - target. Reported per coin and basket, plus a
0-8% drag sweep. Upper bound: realised spot basis unmodelled;
APR on notional, not total capital (~half at 1x both legs,
batch 67 leverage result caps HYPE near 1x anyway).

## Limitations
One window, one funding regime; funding persistence decays by
168h (batch 67), so a 9-month average breakeven is not a
forward promise. Negative-funding hours are already inside the
gross sum. ADL/liquidation/downtime unmodelled.

Result: **PASS** — basket drag-at-4.5% 2.67% APR, zero-breakeven
7.17%, all coins positive; BTC/ETH drag-at-4.5% only ~1.5%
(HYPE-carried). See BACKTEST.md.
