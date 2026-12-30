# winner_expectancy_bp_normalized — backtest (batch 81)

Window t in [1773525600000, 1798639200000) (2026-03-14T22:00Z to 2026-12-30T14:00Z exclusive); BTC/ETH 6,976 bars, HYPE 6,974. Pooled dow+hammer rerun, maker-haircut 9bp RT primary, taker 11bp sensitivity. Counted print +$8,863.40/368/PF1.46 — identical to batches 79/80, extra day closed nothing, not new alpha; diagnostic not double-counted.
Pooled net 36.57bp/trade (gross 45.57, fees 9.00), median -46.91bp — mean/median split again: typical trade loses ~47bp, right tail pays. By coin: BTC 16.27bp (n=119, barely over hurdle), ETH 55.19bp (n=124, 64% of dollar net), HYPE 37.43bp (n=125). By slug: dow 34.74bp, hammer 40.25bp. Taker: pooled 34.57bp, BTC 14.27bp (below hurdle).
Verdict: **PASS** at haircut costs, but BTC is marginal and fails the hurdle at taker costs; ETH carries the book in bp terms even more than in dollars. In-sample selected book; forward OOS contradicts.
