# carry_entry_cost_amortization — backtest (batch 80)

Window t in [1773525600000, 1798552800000)
(2026-03-14T22:00Z to 2026-12-29T14:00Z exclusive); 6,952
aligned funding hours (0.794 years), 289 entry days
(non-overlapping 24h blocks, trailing 16h dropped),
$30k basket ($10k/coin), always-on. Gross basket funding
income $1,755.13; spot drag at 2%/yr $476.16; net after
drag and one 9bp round trip ($27.00) $1,251.96. Cost
models: taker 11bp, maker-naive 3bp, maker-haircut 9bp
round trip (bp of notional). Mean daily net accrual
1.47bp (median entry day 1.58bp).

Basket breakeven hold by entry day (median / p10 / p90
over positive-accrual days; shares over all 289 days,
never-break-even included): taker 11bp 6.4 / 4.3 / 21.7d,
>30d 15.6%, >90d 11.8%; maker-naive 3bp 1.8 / 1.2 / 5.9d,
>30d 11.4%, >90d 10.7%; maker-haircut 9bp 5.3 / 3.5 /
17.8d, >30d 14.9%, >90d 11.4%. Non-positive-accrual
entry days: 10.4% of the basket's — the >90d share is
mostly those never-days, not slow-but-finite holds.

Per coin at 9bp (median / p90, >30d, >90d, nonpos;
mean daily net accrual): BTC 4.6 / 14.9d, 23.2%, 20.1%,
19.4%, 1.16bp; ETH 4.3 / 15.9d, 22.8%, 20.4%, 19.0%,
1.13bp; HYPE 4.0 / 9.8d, 10.4%, 8.0%, 8.0%, 2.11bp.
Taker medians: BTC 5.6d, ETH 5.3d, HYPE 4.9d;
maker-naive medians: 1.5 / 1.4 / 1.3d. Gross funding /
net after drag+9bp per $10k leg: BTC $496.71 / $328.99,
ETH $487.69 / $319.97, HYPE $770.73 / $603.01.

Realised diagnostic (actual days from entry until
cumulative net funding covers the cost, 9bp; median /
p90 / censored at window end): basket 5.8 / 14.0d /
1.4% (taker 7.1 / 18.1d / 1.7%, maker-naive 1.9 / 6.2d /
0.0%); BTC 6.2 / 53.6d / 1.0%, ETH 6.3 / 21.6d / 2.4%,
HYPE 4.6 / 8.2d / 1.0%. Basket realised >30d-or-censored
7.3% vs 14.9% extrapolated — holding through a poor
entry usually works at basket level; BTC alone does not
(p90 53.6d realised vs 14.9d extrapolated).

Verdict: **PASS** the pre-registered gate (basket
maker-haircut median 5.3d < 14d and p90 17.8d < 60d).
Honest read: entry/exit cost is not the binding
constraint on the carry book — a typical entry repays
even taker costs inside a week, and realised holds
confirm it. The binding unknowns remain the ones batch
79 named (true spot-leg drag vs the 2.75%/yr gate
breakeven) plus entry-day luck at the single-coin level:
~1 in 5 BTC/ETH entry days start underwater after drag,
and BTC's realised tail is long. Diversification across
the basket, not cheaper entry, is what tames the tail.
