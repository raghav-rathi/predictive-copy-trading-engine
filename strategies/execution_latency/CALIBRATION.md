# Execution latency — Calibration

## Gate (pre-registered, first)

**PASS iff median REST RTT < 500ms AND modelled 1s-delay entry
cost < 3bp** (worst coin, median 1h range, conservative Brownian
proxy below).

Result: **PASS** — median RTT **283.0ms** (n=40, 0 failures) and
worst-coin (HYPE) 1s delay cost **0.90bp**. Both clear with
margin; even at HYPE's p90 1h range the 1s cost is 1.89bp.

## Method

- Probe: 40 sequential POSTs `{"type": "allMids"}` to
  `https://api.hyperliquid.xyz/info` on a keep-alive session,
  100ms pause, 10s timeout, run once 2026-12-11T14:18:34Z.
  First sample (716.1ms) includes connection/TLS setup and is
  flagged cold; warm median 272.8ms. Runner defaults OFFLINE —
  probe only behind explicit `--probe`; offline reruns preserve
  the probed block and never fabricate a gate verdict (PENDING
  when no probe exists).
- Delay cost: Brownian identity E|move over d s| =
  median_1h_range_bp × 0.5 × sqrt(d/3600), charging the FULL
  expected absolute move as cost (adverse-only drift would be
  ~half). Ranges from cached 1h candles,
  1773525600000 ≤ t < 1796997600000.

## Caveats (read before quoting the number)

- **Proxied egress**: this VM reaches the internet through a
  proxy, so RTT includes that hop. 283ms is this machine's real
  path today, not Hyperliquid's intrinsic latency and not a
  co-located figure.
- **REST ≠ order entry**: `/info` allMids (~25KB response) is
  not a signed `/exchange` order POST, and neither is a
  WebSocket feed. WS would remove per-request HTTP overhead;
  signing adds local CPU. This measures the network leg's
  order of magnitude only.
- **Single snapshot**: one 40-sample run at one time of day.
  p99 (659.6ms) at n=40 is ~worst-observed, not a stable tail.
  Latency under volatility / venue load is unmeasured.
- **Proxy model limits**: Brownian scaling ignores jumps and
  trend continuation. For slow dow/hammer entries delay cost is
  negligible either way; for copying fast wallets, adverse
  drift during delay is exactly the failure mode and this proxy
  would understate it. Do not use this PASS to justify
  sub-minute copy trading (ledger stop-doing list stands).

## Verdict

For the current slow maker book, network latency from this VM is
**not the binding constraint** — a full 1s entry delay costs
~0.9bp worst-coin against a 9bp haircut budget, and median RTT
is ~0.28s. Fees and adverse selection remain the constraint,
exactly as the ledger says.
