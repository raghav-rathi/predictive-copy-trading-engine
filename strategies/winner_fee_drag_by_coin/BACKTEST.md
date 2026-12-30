# winner_fee_drag_by_coin — backtest (batch 81)

Window t in [1773525600000, 1798639200000) (2026-03-14T22:00Z to 2026-12-30T14:00Z exclusive); BTC/ETH 6,976 bars, HYPE 6,974. Pooled dow+hammer rerun, maker-haircut 9bp RT primary, taker 11bp sensitivity. Counted print +$8,863.40/368/PF1.46 — identical to batches 79/80, extra day closed nothing, not new alpha; diagnostic not double-counted.
Pooled fees $2,664.95 = 9.1% of gross wins. By coin: BTC fees $1,093.71 = 13.3% of gross wins (exp $11.82, thinnest), ETH $1,015.62 = 8.2% (exp $45.60), HYPE $555.62 = 6.5% (exp $14.42). By slug: dow 9.3%, hammer 8.8%. Taker: pooled 11.1%, BTC 16.2%.
Verdict: **PASS** — fees are not eating gross wins at haircut costs on any coin; BTC is closest to the edge on every cut (bp, fee share, expectancy), consistent across batch 81. In-sample arithmetic; forward book still negative.
