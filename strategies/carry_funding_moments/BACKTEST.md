# carry_funding_moments — backtest (batch 80)

Window t in [1773525600000, 1798552800000)
(2026-03-14T22:00Z to 2026-12-29T14:00Z exclusive); 6,952
aligned funding hours (0.794 years), $30k basket
($10k/coin). Gross funding income: basket $1,755.13
(BTC $496.71, ETH $487.69, HYPE $770.73 per $10k leg).
No cost model in the shares (gross funding shape; a
constant spot drag would mechanically raise net-income
concentration — see CALIBRATION.md). Net of 2%/yr drag
and one 9bp round trip the basket kept $1,251.96
(carry_entry_cost_amortization, same window).

Basket hourly funding: mean 0.084bp/h (7.37% gross APR
at the mean), std 0.067bp, skew 0.30, excess kurtosis
8.37. Quantiles bp/h: p1 -0.111, p5 -0.029, p25 0.052,
p50 0.096, p75 0.125, p95 0.125, p99 0.295. Top-decile
income share 20.9%, top-1% share 4.7% (net-income
denominator). Negative hours 9.0%, longest negative
run 29h.

Per coin (mean bp/h / gross APR, std, skew, excess
kurtosis, top-decile / top-1% share, negative hours,
longest negative run): BTC 0.071 / 6.26%, 0.080bp,
-1.24, 3.79, 18.8% / 3.0%, 17.6%, 45h; ETH 0.070 /
6.15%, 0.087bp, -1.87, 6.74, 18.8% / 2.7%, 17.3%, 64h;
HYPE 0.111 / 9.71%, 0.133bp, +3.25, 41.32, 25.6% / 8.7%,
9.6%, 13h. Quantiles bp/h: BTC p1 -0.176, p5 -0.096,
p25 0.029, p50/p75/p95/p99 all 0.125; ETH p1 -0.242,
p5 -0.104, p25 0.035, p50-p99 all 0.125; HYPE p1
-0.256, p5 -0.077, p25/p50/p75/p95 all 0.125, p99
0.625. The 0.125bp/h rate is the modal/default funding
rate: BTC/ETH sit at it at least half the time and
rarely exceed it (p99 = default), so their distributions
are a capped drip with a negative tail; HYPE exceeds it
in spikes (p99 = 5x default).

Verdict: **PASS** the pre-registered gate (basket
top-decile income share 20.9% < 50%). Honest read:
always-on carry does not need to catch spikes — four
fifths of basket income arrives outside the top-decile
hours, which is exactly why gated entry (batch 77)
cannot beat always-on by timing: there is no spike
concentration to harvest, and BTC/ETH upside is capped
at the default rate while their downside is not. The
risk shape is instead slow bleed (ETH negative runs to
64h, ~17.5% negative hours on BTC/ETH) plus HYPE tail
dependence for the basket's above-default income.
