# carry_leverage_buffer — calibration (batch 67, pre-registered)

Question: how much perp margin does delta-neutral carry
(long spot / short perp) actually need so that a violent
rally cannot liquidate the short leg before margin can be
topped up from the spot side? The ledger's carry direction
says "<=2x perp leverage with a wide margin buffer
(one-leg liquidation/ADL is the real risk)". This unit puts
numbers on "wide".

Method: per coin (BTC/ETH/HYPE), 1h candles and hourly
funding bound to t in [1773525600000, 1797429600000)
(6,640h, 2026-03-14T22:00Z to 2026-12-16T14:00Z exclusive).
Worst adverse 7-day move = max over t of
close[t+168h]/close[t] - 1 (adverse is up, against the
short perp), pairs only where both timestamps sit exactly
168h apart on the hourly grid; an intraperiod high-based
sensitivity (max high in (t, t+168h] vs close[t]) is
reported alongside, since liquidation triggers intraperiod,
not at the 7-day close. Liquidation distance at leverage L
is approximated as 1/L - 0.5% maintenance buffer: 99.5% at
1x, 49.5% at 2x, 32.8% at 3x. Margin buffer needed so the
worst 7d move consumes <50% of posted margin:
margin/notional > worst_move / 0.5. Funding APR follows
carry_coin_concentration conventions ($10k notional/coin,
maker both-legs 11bp round trip once, spot-drag scenarios
0/2/5% APR, headline net at 2%), expressed also as return
on margin at 2x (net APR x 2) and return on total capital
at 2x (net APR / 1.5, spot leg fully funded).

Gate (fixed before running): PASS only if at 2x leverage
the liquidation distance (49.5%) exceeds 2x the worst
observed 7-day adverse move for ALL 3 coins — i.e. the
worst rally in the window would have consumed less than
half the 2x margin buffer's liquidation headroom. All-3,
not 2-of-3: liquidation is a per-position event, and the
coin that fails is the one that blows up. Rationale for
2x headroom: the observed maximum is a sample statistic,
not a bound; a buffer that merely covers history once is
one worse week from liquidation.

Limitations: liquidation distance is the textbook
approximation — venue maintenance tiers, mark vs last
price, funding accrual into margin, partial liquidation
and ADL are unmodelled; worst observed move understates
the true tail (and the high-based sensitivity already
exceeds close-to-close); funding APR is an upper bound
(spot basis unmodelled); return on margin ignores spot
capital, return on total capital includes it.
