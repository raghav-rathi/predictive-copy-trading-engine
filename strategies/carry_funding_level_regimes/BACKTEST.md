# carry_funding_level_regimes — backtest (batch 71)

Basket (267 daily samples, 237 assigned): trailing->forward
7d APR by causal expanding quintile — Q1 1.2->6.4% (n14),
Q2 5.2->7.3% (n22), Q3 6.3->8.4% (n40), Q4 8.1->8.4% (n79),
Q5 10.3->8.3% (n82). Q5-Q1 = 1.87pp (gate >=2.0pp), Q5>Q3
fails (8.3 vs 8.4), quintile Spearman 0.70, trail/fwd corr
0.43. Forward APR is positive in every quintile — even the
cheapest trailing regime paid 6.4% next week.

Per coin: BTC Q1 -1.6->4.1% (n5) to Q5 9.1->7.6% (n106),
spread 3.51pp, corr 0.50. ETH -2.0->4.7% (n27) to
9.9->7.8% (n91), spread 3.18pp, corr 0.33. HYPE 4.6->10.3%
(n12) to 16.3->10.6% (n52), spread 0.29pp, corr 0.11 —
rich HYPE funding mean-reverts to ~10% regardless.

Verdict: **FAIL** on both gate legs, narrowly on spread.
There is real but modest persistence in BTC/ETH and none in
HYPE; at basket level the top quintile buys no more forward
funding than the middle. Sizing carry up on rich trailing
funding is not justified by this window — and any sizing
rule would still owe spot-leg churn/fees (not modelled).
Caveats: expanding quintiles are unbalanced under trending
funding (BTC Q1 n=5, basket Q1 n=14 — thin), adjacent
forward windows overlap 6/7, one regime, in-sample.
