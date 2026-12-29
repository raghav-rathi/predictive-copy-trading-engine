# carry_basket_weighting_sweep — backtest (batch 80)

Window t in [1773525600000, 1798552800000)
(2026-03-14T22:00Z to 2026-12-29T14:00Z exclusive); 6,952
aligned funding hours, $30k basket (BTC/ETH/HYPE), always-on.
Cost model: maker-haircut 9bp round trip primary (entry+exit on
full notional, plus 9bp on one-way rebalancing turnover), taker
11bp sensitivity; spot drag 2%/yr while deployed (always).
Tilts rebalance every 720h from trailing 720h; first month
equal-weight for all schemes (no lookahead).

- equal: gross APR 7.37%, net APR 5.26% (taker 5.23%),
  funding $1,755 (BTC $497 / ETH $488 / HYPE $771), turnover 0.
- funding_proportional: gross APR 7.95%, net before turnover
  5.84%, net APR 5.72% (taker 5.67%), funding $1,894
  (BTC $419 / ETH $411 / HYPE $1,063), turnover 1.04x basket
  over 9 rebalances (cost $28), avg weights BTC 0.26 / ETH 0.27
  / HYPE 0.47, final weights 0.32 / 0.21 / 0.46.
- inverse_volatility: gross APR 7.18%, net before turnover
  5.07%, net APR 4.95% (taker 4.90%), funding $1,710
  (BTC $604 / ETH $541 / HYPE $566), turnover 1.05x basket over
  9 rebalances (cost $28), avg weights BTC 0.39 / ETH 0.36 /
  HYPE 0.25.

Verdict: **FAIL** the pre-registered gate — best non-equal
(funding_proportional) beat equal by +0.46pp net, short of the
>0.5pp required. Honest read: turnover is cheap at monthly
cadence (~0.12pp/yr), so the tilt's gross gain (+0.58pp)
mostly survives costs; but the gain is a HYPE-concentration
effect — the scheme simply held more of the coin that paid
most, in a window where the richest payer stayed rich.
Inverse-volatility actively hurt: it underweights HYPE
(0.25 avg) because HYPE funding is the most volatile, trading
away the richest stream for steadiness the book does not need.
Equal weight stands; a funding tilt is a hypothesis for forward
paper, not a proven upgrade.
