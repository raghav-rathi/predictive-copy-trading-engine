# Execution-layer A/B v2 + cost-model calibration (batch 59)

Ledger experiment #5, second pass. Batch 57 re-ran
`day_of_week_effect`, `hammer` and `pmo_price_momentum` under
taker / maker-naive / maker-haircut on the window ending
2026-12-06 and graduated dow + hammer (pmo marginal). This unit
re-runs the same three engines, **unchanged**, on the batch-59
extended window (ending 2026-12-08 14:00 UTC), and closes the
measurement gap batch 57 left open: a stdlib-only WebSocket
client against `wss://api.hyperliquid.xyz/ws` (subscribe-only,
never places orders) that measures subscribe-to-first-message
time and the server-timestamp vs local-receipt delay
distribution.

## Question

Do dow + hammer still survive the maker-with-haircut model on
fresh data — and is the 3bp/side adverse-selection haircut
still the right calibration now that the repo has its own
measured markouts (`strategies/markout_universe/results.json`)?

## Mechanism

No new signal logic. Same harness as batch 57
(`strategies/backtest.py run_backtest`, funding OFF, $10k/coin),
same three cost models plus the 2bp/side sensitivity, one
shared window. Each strategy keeps its own indicators, signals,
risk config and WARMUP (dow 30, hammer 60, pmo 150); only
`fee_rate` / `slippage_rate` are overridden per cost model.

- **Window**: t in [1773525600000, 1796738400000) =
  2026-03-14 22:00 UTC → 2026-12-08 14:00 UTC. Local candle
  cache `data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6,448
  bars, HYPE 6,446).
- **Cost models**: taker 11bp RT, maker-naive 3bp RT,
  maker-haircut 9bp RT (graduation model), sensitivity
  haircut-2bp 7bp RT. See `cost_models.py`.
- **Latency**: `latency.py` — REST RTT (n=20) + stdlib WS
  client (CONNECT proxy, TLS, RFC 6455 handshake + frame
  codec, ping/pong, fragmentation). Subscribe-only.

## Graduation rule

A strategy graduates to forward paper **only if net > 0
under `maker_haircut`** (3bp/side). The naive model never
graduates anything on its own.

## Results (headline)

| Strategy | Taker 11bp | Maker-naive 3bp | Maker-haircut 9bp | Haircut 2bp sens. | Verdict |
|---|---|---|---|---|---|
| day_of_week_effect | +$6,166 | +$7,793 | +$6,566 | +$6,970 | **GRADUATE** |
| hammer | +$3,505 | +$4,341 | +$3,712 | +$3,920 | **GRADUATE** |
| pmo_price_momentum | −$1,235 | +$5,083 | +$217 | +$1,751 | **GRADUATE*** |

\* pmo graduates by the letter of the rule (+$217.48 on 1,082
trades, PF 1.00, expectancy $0.20/trade) — effectively
breakeven, HYPE-carried, BTC/ETH still negative under the
haircut. Marginal pass, not a robust one — same verdict as
batch 57. Full tables, per-coin splits and caveats in
`BACKTEST.md`.

**Graduation re-confirmation: dow + hammer both survive the
haircut model on the fresh window, again.** Hammer's numbers
are byte-identical to batch 57 (119 trades, +$3,712.15) because
no hammer fired Dec 6–8 — that is expected, not a bug (see
`BACKTEST.md`). Dow added one Monday-long leg per coin in the
extra two days and lost $102 on it; its haircut net moved
$6,667 → $6,566.

**Haircut calibration: 3bp/side HOLDS.** Zhai's 3.11bp
top-ventile 10s markout remains the anchor, and the repo's own
600s-horizon markouts are consistent with it: the toxic tail
shows 5–11bp at 600s (larger than 3.11bp, as expected since
markouts grow with horizon), while the median wallet shows only
~1.4–2.1bp — so charging 3bp/side assumes every fill is
toxic-tail, i.e. a conservative upper bound. See
`CALIBRATION.md` for the numbers and the horizon-mismatch
caveat.

**Latency (measured, not modelled).** REST RTT n=20:
median 528.9ms, p95 681.2ms (batch 57: median 436.6 / p95
532.0, n=10 — same ~0.4–0.9s band, noisy). WS feed:
subscribe → first message 257.1ms, → first trade 274.3ms;
257 messages in 60s, 248 with server timestamps; raw
server→receipt delay median −350.1ms (the VM clock lags the
server by ~0.4–0.8s, so raw delays are negative), corrected
median +493.2ms / p95 +880.9ms — but the correction carries
±0.5s of Date-header granularity, so the defensible claim is
"sub-second, effectively real-time". A ~1% tail of trades
(3/248) arrives 2–22s after its server timestamp. `allMids`
messages carry no server timestamp, so that channel's delay is
unmeasurable — reported as null, not zero. No order was ever
placed; order-ack timing remains unmeasured by design.

## Files

- `cost_models.py` — the three cost models + sensitivity, `with_costs` (identical to batch 57).
- `latency.py` — REST RTT, clock-skew measurement, stdlib WS client + `measure_ws`.
- `ab.py` — the A/B: imports the three strategies, runs the harness, combines coins, graduation rule.
- `run_ab.py` — runner: prints the 3×4 table + latency, dumps `results.json`.
- `test_execution_ab_v2.py` — 30 unit tests (synthetic data only, no network; pass with HOME pointed at an empty dir).
- `results.json` — the full run output (per-coin + combined, all models, latency).
- `BACKTEST.md` — the real results.
- `CALIBRATION.md` — haircut re-check against measured markouts, sensitivity, latency method + findings.

## Sources

- Repo ledger fee math: `AGENTS.md` ("Fee math", "Research review — 2026-12-06", experiment #5).
- Zhai, D. (2026). *Public Trader Identity: Adverse Selection and Return Predictability.* https://arxiv.org/pdf/2608.04373v2.pdf — top-ventile wallets: 3.11bp 10s markouts after controls; Spearman ρ = 0.52 across adjacent 10-day windows.
- Measured markouts: `strategies/markout_universe/results.json` (W1 2026-11-17–27, W2 2026-11-27–12-07; batch 58: persistence ρ 10min 0.321 / 15min 0.086 / 60min −0.136).
- Batch records: `day_of_week_effect` batch 49 (+$5,064), `hammer` batch 52 (+$3,665), `pmo_price_momentum` batch 56 (−$1,462, gross +$6,997); batch-57 A/B re-runs in `strategies/execution_ab/`.

## Reproduce

From repo root:

    python3 strategies/execution_ab_v2/run_ab.py
    python3 -m unittest discover -s strategies/execution_ab_v2 -t .
