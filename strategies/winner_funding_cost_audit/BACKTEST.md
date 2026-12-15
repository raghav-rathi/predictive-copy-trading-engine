# winner_funding_cost_audit — backtest (batch 66)

Window t in [1773525600000, 1797343200000); funding cache bound
to the same window, 6616 hourly bars/coin. Coverage complete:
354/354 trades, 5721/5721 expected funding bars found.

Haircut: net funding **-$101.05** (paid $241.30, received
$140.25) = -0.34bp/trade mean, -0.35bp notional-weighted,
-0.77% of gross PnL ($13,144.22). Funding-adjusted net
$10,454.73, PF 1.59 (vs $10,555.77 / 1.60 unadjusted). Splits:
dow +$15.40 (+0.21bp/trade, Thursday shorts collect), hammer
-$116.45 (-1.40bp/trade, long-biased, longer holds); longs
-$217.90 (-1.38bp), shorts +$116.86 (+1.27bp); by coin BTC
-$16.41, ETH -$50.81, HYPE -$33.83. Worst single trade: hammer
ETH long -$7.49 (-4.62bp); worst bp: hammer BTC long -9.12bp
(-$5.53). Taker: net funding -$100.79, same -0.34bp/trade.

Verdict: **PASS** — |funding| 0.77% of gross (< 10% gate) and
0.34bp/trade (< 2bp gate). The use_funding=False assumption is
safe at this hold profile; funding is ~1/25th of the fee bill
($2,588 haircut), not a hidden killer. Caveat: notional held
at entry value (no MTM re-margining of funding), matching the
harness convention.
