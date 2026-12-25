# carry_funding_beta_market — Calibration (batch 76)

## Question
The always-on carry book (short perp + long spot, $10k/coin,
BTC/ETH/HYPE) is sold as market-neutral. Is its daily funding
income actually uncorrelated with BTC's daily move, or does
funding dry up / turn negative exactly on down days (when a
diversifier is needed most)?

## Gate (pre-registered, before running)
PASS iff |basket daily Pearson corr| <= 0.30, where basket daily
income is the summed BTC+ETH+HYPE funding income per UTC day
and the market variable is BTC's daily log return (last hourly
close of the day vs last hourly close of the previous day).
FAIL means carry income carries material market beta and must
not be sized as a diversifier. Threshold fixed before any
batch-76 run; not tuned after.

## Method
Hourly funding, window t in [1773525600000, 1798207200000)
(2026-03-14T22:00Z to 2026-12-25T14:00Z exclusive), aligned on
common timestamps; near-full UTC days (>=20 aligned hours) with
a BTC close that day and the previous day. Per coin and basket:
Pearson corr of daily income vs BTC daily log return, beta as
the OLS slope expressed in income $ per 1% BTC move, and corr
restricted to BTC down-days. Funding-income diagnostic only;
spot leg, spot costs/drag and perp price PnL not modelled —
the hedge is assumed perfect, which is exactly the assumption
under test only for the funding leg.

## Limitations
Contemporaneous correlation only (no lead/lag); daily income is
autocorrelated (funding half-life ~5.9h, batch 74), so corr is
descriptive, not a significance test. BTC is the market proxy;
ETH/HYPE idiosyncratic moves are not separated. Partial edge
days are dropped, not scaled.

Result: PASS — basket daily corr +0.022 vs gate |corr| <= 0.30. See BACKTEST.md.
