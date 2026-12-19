# carry_funding_dispersion — backtest (batch 70)

6,712 aligned hours. Spread (max-min across BTC/ETH/HYPE):
mean 0.111 bp/hr (9.74pp APR), median 0.084 bp/hr (7.34pp),
p90 0.250 bp/hr (21.87pp), max 2.752 bp/hr (241.05pp).

Per coin: BTC APR 6.15%, richest in 48.9% of hours; ETH 6.14%,
18.3%; HYPE 9.70%, 32.8% (HYPE's APR is episodic — richest
only a third of hours despite the highest mean).

Rotation-gain UPPER BOUND: always-best-coin APR 11.93% vs
equal-weight basket 7.33% = +4.61pp ($461/yr per $10k),
before rotation costs. Spread autocorrelation: lag-1h 0.663,
lag-24h 0.162.

Verdict: **FAIL** on the persistence leg. Dispersion is real
and the ex-post prize clears 2pp easily, but by 24h the
spread has largely reshuffled (autocorr 0.162 < 0.2), so a
daily rotation signal is chasing yesterday's richness — and
the causal capture would be a fraction of the 4.61pp bound
before churn costs on both perp and spot legs. Intraday
persistence (lag-1h 0.663) is the only thread left, and it
would need hourly rotation whose costs likely eat the prize.
Do not build a daily funding-rotation overlay on this evidence.
