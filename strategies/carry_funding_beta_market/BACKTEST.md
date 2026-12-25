# carry_funding_beta_market — backtest (batch 76)

Window t in [1773525600000, 1798207200000); 6,856 aligned
funding hours, 285 near-full UTC days with a BTC daily log
return (mean -0.13%/day, std 2.45%/day; 144 down-days).
Basket APR 7.36%, basket funding income $1,728.05 over the
window on $30k notional (funding income only — spot leg,
spot costs/drag, and perp price PnL not modelled; this income
is the same carry book counted in prior carry units, not new
or double-counted PnL).

Daily income vs BTC log return: basket corr +0.022, beta
+$0.03 per 1% BTC move, intercept $6.05/day, down-day corr
-0.049, mean income $6.12/day down vs $5.97/day up.
Per coin corr: BTC -0.013 (beta -$0.01/1%), ETH +0.075
(+$0.05/1%), HYPE -0.014 (-$0.01/1%, down-day corr -0.134).
Mean daily income: BTC $1.70, ETH $1.69, HYPE $2.66.

Verdict: **PASS** the pre-registered gate (|basket corr|
0.022 <= 0.30), and not marginally — the point estimate is
near zero and down-day income is if anything slightly higher.
Honest caveats: contemporaneous daily corr only; a funding
collapse lagging a crash by days would not show here, and the
window contains no liquidation-cascade regime. The result
supports sizing carry as a diversifier for its funding leg;
it says nothing about spot/perp hedge integrity under stress.
