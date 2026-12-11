# Execution latency — measurement + delay-cost model (batch 62)

Not a strategy backtest: a live RTT measurement (one opt-in
probe run) plus an offline delay-cost model over the cached
1h candle window 1773525600000 ≤ t < 1796997600000.

## REST RTT probe (2026-12-11T14:18:34Z)

POST `https://api.hyperliquid.xyz/info` `{"type": "allMids"}`,
keep-alive session, n=40, failures=0.

| min | median | warm median | mean | p90 | p99 | max (= cold first) |
|---|---|---|---|---|---|---|
| 193.7ms | **283.0ms** | 272.8ms | 273.7ms | 341.6ms | 659.6ms | 716.1ms |

## Delay-cost model (Brownian upper-bound proxy)

cost_bp = median_1h_range_bp × 0.5 × sqrt(delay_s / 3600),
full expected absolute move charged as cost.

| coin | bars | median range | p90 range | 0.25s | 0.5s | 1s | 2s |
|---|---|---|---|---|---|---|---|
| BTC | 6520 | 47.75bp | 116.27bp | 0.199bp | 0.281bp | 0.398bp | 0.563bp |
| ETH | 6520 | 61.28bp | 144.59bp | 0.255bp | 0.361bp | 0.511bp | 0.722bp |
| HYPE | 6518 | 108.21bp | 226.54bp | 0.451bp | 0.638bp | **0.902bp** | 1.275bp |

Worst coin HYPE: 1s delay = 0.90bp ≈ 10% of the 9bp
maker-haircut round-trip budget; 2s = 1.28bp ≈ 14%. At HYPE's
p90 range, 1s = 1.89bp — still under the 3bp gate.

## Gate

Median RTT 283.0ms < 500ms **and** 1s delay cost 0.90bp < 3bp
→ **PASS**. Caveats (proxied egress, REST vs WS/order-entry,
single snapshot, Brownian proxy) in CALIBRATION.md — the PASS
applies to the slow maker book, not to fast copy trading.
