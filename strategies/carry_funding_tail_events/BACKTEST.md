# carry_funding_tail_events — backtest (batch 71)

Basket (equal-weight, 6,736h, APR 7.34%, net +$1,693 on
$30k): top-1% hours = 4.7% of net income, top-5% = 13.7%
(gate <=50%), top-10% = 21.2%; top-5% = 13.0% of gross
positive income, mean top-5% hour 20.1% APR. Negative tail
is smaller still: bottom-5% = -4.9% of net, bottom-1% =
-2.0%, bottom-10% = -5.5% (basket netting hides per-leg
bleed; gross negative -$94 vs gross positive +$1,787).

Per coin ($10k each): BTC APR 6.16%, net +$474, top-1/5/10%
= 3.1/10.2/19.1% of net, bottom-5% -10.6%, bottom-10%
-15.6%. ETH 6.15%, +$473, 2.8/9.9/18.8%, bottom-5% -13.8%,
bottom-10% -19.1% (deepest negative tail). HYPE 9.70%,
+$746, 8.8/20.4/26.1% (most concentrated; top-5% mean hour
39.6% APR), bottom-5% -8.7%.

Verdict: **PASS**, comfortably. Income accrues broadly —
missing the best 5% of hours costs ~14% of basket income,
not half of it — so always-on carry does not depend on
catching rare spikes, and brief forced exits are survivable
on the income side. Caveat: funding only; spot-leg drag,
fees and liquidation risk not modelled, and concentration
says nothing about tail-hour predictability. One regime.
