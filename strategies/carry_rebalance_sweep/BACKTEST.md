# Carry rebalance sweep — backtest (batch 64, real cache numbers)

Funding window [1773525600000, 1797170400000): 2026-03-14 22:00
-> 2026-12-13 14:00 UTC excl., 6,568 common hours, $10k notional.
Cost model: maker both legs, 11bp RT once entry+exit; each
rotation 11bp RT on rotated notional (2/3 leaving the basket,
1.0 coin-to-coin, 0 if unchanged). Spot drag scenarios 0/2/5%
APR; gate at 2%. Upper-bound accounting (spot basis/non-fill/
ADL unmodelled); APR on notional, not spot+margin capital.

Baseline replication: equal-weight basket on the batch-62 window
[1773525600000, 1796997600000) nets **5.18%** APR after 2% drag
(delta +0.001pp vs carry_deployment) — methodology replicated
before extending. On the extended window never-rotate is 5.17%.

## Results by frequency

| book | gross $ | gross APR | rotations (switches) | rotation cost | net APR drag0 | net APR drag2 | net APR drag5 | net $ @2% |
|---|---|---|---|---|---|---|---|---|
| never | $548.87 | 7.32% | 0 (0) | $0.00 | 7.17% | **5.17%** | 2.17% | $387.91 |
| monthly (720h) | $657.58 | 8.77% | 9 (5) | $51.33 | 7.94% | **5.94%** | 2.94% | $445.29 |
| weekly (168h) | $645.43 | 8.61% | 39 (18) | $194.33 | 5.87% | **3.87%** | 0.87% | $290.14 |
| daily (24h) | $694.87 | 9.27% | 267 (33) | $359.33 | 4.33% | **2.33%** | -0.67% | $174.58 |

Uplift vs never at 2% drag: monthly **+0.77pp**, weekly -1.30pp,
daily -2.85pp (drag-invariant: drag is common to all books).
Hourly net @2% drag: expectancy/day $1.46 never / $1.85 monthly
/ $1.81 weekly / $1.99 daily; Sharpe 82.7 / 60.9 / 64.0 / 68.2
(funding-accrual Sharpe, not comparable to price-book Sharpes);
max DD -$14.12 / -$4.23 / -$21.86 / -$8.99.

Occupancy: monthly holds HYPE 76% of hours, ETH 22%, BTC 0%
(2.6% initial basket week); weekly HYPE 64% / ETH 20% / BTC 13%;
daily HYPE 63% / ETH 24% / BTC 11%. The trailing-7d pick is
mostly a HYPE-concentration device in this window — monthly
captures most of that gross uplift (+$108.71 vs never) for only
5 switches ($51.33); daily captures more gross (+$145.99) but
pays $359.33 to chase it. Consistent with carry_stress: weekly
rotation cost alone was already fatal there (-0.54% APR); here
weekly rotation also fails net of its gross benefit.

## Verdict

Gate **PASS**: monthly rotation beats never-rotate by +0.77pp
net APR after costs at 2% drag (> +0.5pp required). Honest
qualifiers: the uplift is one coin's regime (HYPE funding >>
BTC/ETH this window) harvested by concentration, so the book
gives up basket diversification and takes single-coin basis/
liquidation risk; 9 monthly decisions is a tiny sample; and the
rule was evaluated in-sample on the same window that made HYPE
look good. Weekly/daily rotation is falsified as churn. If
rotation is ever deployed, monthly is the only frequency this
evidence supports — and forward paper should arbitrate.
