# carry_funding_drawdown — backtest (batch 73)

Basket (equal-weight, 6,784 aligned hours, APR 7.34%, net
+$1,706 on $30k): gross max drawdown $32.35 (0.108% of
notional), peak 2026-04-14T14:00Z to trough
2026-04-19T23:00Z; longest underwater 427h
(2026-04-14T15:00Z to 2026-05-02T09:00Z), 1,229 underwater
hours total. After 2%/yr spot drag accrued hourly: max
drawdown $42.36 (0.141%; gate <=1.0% / $300), peak
2026-04-14T09:00Z to trough 2026-04-23T20:00Z, longest
underwater 600h (to 2026-05-09T09:00Z), final equity
+$1,241. Ends at peak in both curves.

Per coin ($10k each): BTC APR 6.17%, gross max DD $14.86
(0.149%), longest underwater 1,042h; after drag $30.72
(0.307%), underwater 1,797h (~75 days, Mar 29–Jun 12) —
the weak April bit BTC longest. ETH 6.16%, gross $23.70
(0.237%), 619h; after drag $31.41 (0.314%), 856h. HYPE
9.70%, gross $3.37 (0.034%), 77h; after drag $4.67
(0.047%), 194h. Basket diversification cuts underwater
time well below BTC/ETH alone.

Verdict: **PASS**, comfortably. Negative funding alone
never threatened more than ~0.14% of notional after drag in
this window; the binding risk for a carry holder is not
funding drawdown but spot/perp basis moves, margin and
liquidation, none of which are modelled here. The 2%/yr
drag is a flat sensitivity, not a measured spot cost. One
regime: a future sustained negative-funding regime could
draw down far deeper.
