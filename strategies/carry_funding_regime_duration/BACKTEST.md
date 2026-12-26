# carry_funding_regime_duration — backtest (batch 77)

Window t in [1773525600000, 1798293600000)
(2026-03-14T22:00Z to 2026-12-26T14:00Z exclusive);
6,880 aligned funding hours. Gate rate 2.5e-5/hr
(0.0025%/hr, ~21.9% APR). Regime-persistence diagnostic
only; no trades, spot leg/costs not modelled (same carry
book as prior units, nothing double-counted).

Above-gate regimes barely exist. Basket: 57 runs,
median 1.0h, mean 1.8h, p90 4.0h, max 5h, above gate
1.5% of hours, P(run >= 24h) = 0%, P(run >= 168h) = 0%,
72.6 implied entries/year entering at every run start.
Per coin: BTC 8 runs, median 1.0h, max 7h, 0.3% of hours;
ETH 7 runs, median 1.0h, max 4h, 0.2%; HYPE 86 runs,
median 2.0h, mean 2.7h, p90 6.0h, max 13h, 3.4% of hours,
109.5 entries/year. No coin ever sustained the gate for
even one day, let alone the 7-day minimum hold.

Negative regimes are more persistent but still short:
basket 260 runs, median 1.0h, max 29h, 9.1% of hours;
BTC median 2.0h/max 45h (17.8% of hours), ETH median
2.0h/max 64h (17.3%), HYPE median 1.0h/max 13h (9.7%).

Verdict: **FAIL** the pre-registered gate (basket median
run 1.0h vs >= 24h) — by an order of magnitude. Honest
read: 2.5e-5/hr is twice Hyperliquid's 1.25e-05 default
rate (see carry_funding_gap_audit, batch 77: funding
pins at the default for weeks), so the gate selects only
brief premium spikes, not regimes. A carry v2 that waits
for >2.5e-5/hr and then holds 7 days would enter ~73x/yr
on 1-hour spikes and hold through mostly default/negative
funding — the persistence premise is false at this
threshold. Either the entry gate must sit near/below the
default rate (i.e. always-on carry, as batches 62-76
assumed), or entry must key on a smoothed/averaged rate
rather than the hourly print. Do not build the gated
entry as specified.
