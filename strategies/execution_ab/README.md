# Execution-layer A/B + cost-model calibration (batch 57)

Ledger experiment #5 (repo-root `AGENTS.md`): measure whether the
ledger's registry winners survive cheaper execution, and
calibrate the adverse-selection haircut a maker actually pays.

## Question

Batches 54–56 were gross-positive and lost ONLY after taker
fees. The two registry winners (`day_of_week_effect` +$5,064,
batch 49; `hammer` +$3,665, batch 52) and batch 56's
gross-positive `pmo_price_momentum` were all scored under the
11bp taker model. Does any of them survive when execution
gets cheaper — and how much of the saving does adverse
selection eat?

## Mechanism

No new signal logic. This unit re-runs the three existing
engines, unchanged, under three cost models, on one shared
window, with the shared harness:

- **Signals**: each strategy's own `indicators.py` /
  `signals.py`, imported directly — no re-implementation.
- **Risk**: each strategy's own `risk.py` `RiskConfig` and
  `WARMUP` (day_of_week_effect 30, hammer 60,
  pmo_price_momentum 150). Only `fee_rate` / `slippage_rate`
  are overridden per cost model (`cost_models.with_costs`
  uses `dataclasses.replace`, so every other parameter is
  byte-identical).
- **Harness**: `strategies/backtest.py run_backtest`, which
  charges `(fee_rate + slippage_rate)` per side on entry +
  exit notionals. Funding OFF, $10k start per coin.
- **Window**: t in [1773525600000, 1796565600000) =
  2026-03-14 22:00 UTC → 2026-12-06 14:00 UTC. Local candle
  cache `data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6400
  bars, HYPE 6398).

## The three cost models

| Model | fee/side | slip/side | Round trip | What it is |
|---|---|---|---|---|
| `taker` | 0.045% | 0.01% | **11bp** | Honest taker model, all batches 11–56 |
| `maker_naive` | 0.015% | 0.00% | **3bp** | Post-only at the touch, no adverse selection — optimistic bound |
| `maker_haircut` | 0.015% | 0.03% | **9bp** | Graduation model: maker fee + 3bp/side adverse-selection haircut |

Plus a **sensitivity** run of the haircut model at 2bp/side
slippage (7bp round trip), reported alongside — the verdict
must not be hostage to one calibration choice. See
`CALIBRATION.md` for the haircut justification (Zhai 2026:
top-ventile wallets' aggressive orders show ~+3.11bp
10-second markouts after controls).

## Latency method

`latency.measure_once(n=10)`: timed REST POSTs to
`https://api.hyperliquid.xyz/info` (`{"type": "allMids"}`),
`time.perf_counter()` around `urllib.request.urlopen`.
Each sample includes connection setup (urllib opens a new
connection per request), so this is a conservative
per-request measure. Stats via `latency.summarize`
(min/median/p95/mean/max, p95 linear-interpolated).

WebSocket ack timing is **deferred, not measured**: no
websocket-client dependency exists and a hand-rolled stdlib
WS client (handshake + frame codec) is out of scope for this
unit. See `CALIBRATION.md` for the reason and the 7-day plan.

## Graduation rule

A strategy graduates to forward paper **only if net > 0
under `maker_haircut`** (3bp/side). The naive model never
graduates anything on its own.

## Results (headline)

| Strategy | Taker 11bp | Maker-naive 3bp | Maker-haircut 9bp | Haircut 2bp sens. | Verdict |
|---|---|---|---|---|---|
| day_of_week_effect | +$6,269 | +$7,890 | +$6,667 | +$7,070 | **GRADUATE** |
| hammer | +$3,505 | +$4,341 | +$3,712 | +$3,920 | **GRADUATE** |
| pmo_price_momentum | −$1,399 | +$4,873 | +$43 | +$1,566 | **GRADUATE*** |

\* pmo graduates by the letter of the rule (+$42.86 on 1,075
trades, PF 1.00, expectancy $0.04/trade) — effectively
breakeven, HYPE-carried, BTC/ETH still negative under the
haircut. Treat as a marginal pass, not a robust one. Full
tables, per-coin splits and caveats in `BACKTEST.md`.

## Files

- `cost_models.py` — the three cost models + sensitivity, `with_costs`.
- `latency.py` — REST RTT measurement, stats, WS deferral, 7-day plan.
- `ab.py` — the A/B: imports the three strategies, runs the harness, combines coins, graduation rule.
- `run_backtest.py` — runner: prints the 3×3 table + sensitivity + latency + verdicts, dumps JSON.
- `test_execution_ab.py` — unit tests (no network; mock all HTTP).
- `BACKTEST.md` — the real results.
- `CALIBRATION.md` — haircut justification, sensitivity, latency method + 7-day plan, what was NOT measured.

## Sources

- Repo ledger fee math: `AGENTS.md` ("Fee math", "Research review — 2026-12-06", experiment #5).
- Zhai, D. (2026). *Public Trader Identity: Adverse Selection and Return Predictability.* https://arxiv.org/pdf/2608.04373v2.pdf — top-ventile wallets: 3.11bp 10s markouts after controls; Spearman ρ = 0.52 across adjacent 10-day windows.
- Batch records: `day_of_week_effect` batch 49 (+$5,064), `hammer` batch 52 (+$3,665), `pmo_price_momentum` batch 56 (−$1,462, gross +$6,997).

## Reproduce

From repo root:

    python3 strategies/execution_ab/run_backtest.py
    python3 -m unittest discover -s strategies/execution_ab -t .
