# wallet_flow_gate — Backtest

Batch 59. Window t in [1773525600000, 1796738400000) — 2026-03-14 22:00
UTC → 2026-12-08 14:00 UTC exclusive. BTC/ETH 6,448 bars, HYPE 6,446.
$10k start equity per (strategy, coin) run, funding off, 1% risk/trade,
2xATR stop / 3xATR trail (the base strategies' own risk configs).

Flow data: live `userFillsByTime` fetch, 15 vault wallets
(`strategies/markout_universe/vault_targets.json`), 2026-12-08, 9.5 min,
**186,927 fills, 0 errors, 0 truncated chunks, 0 timed-out wallets**.
64,419 fills in BTC/ETH/HYPE; 122,508 in other coins (ignored by the
gate); 0 fills with unreadable direction. First non-NaN flow z:
2026-04-14 for all three coins (day 32 of the window — the value day
plus 30 prior days). Daily flow is heavy-tailed: BTC mean −$8,555/day,
std $997k (min −$3.96M, max +$4.82M); ETH std $41k; HYPE std $68k.
z > 0 on 125/239, 123/239, 116/239 valid days (BTC/ETH/HYPE) —
balanced, as a z-score should be. Concentration note: AIQuantPulse
alone is 29.4% of tracked fills; Black Ops and Ultron are 100% BTC.

Gate (fixed a priori, threshold 0, never tuned): LONG entries only when
flow z > 0, SHORT entries only when z < 0, using the LAST COMPLETED
day's flow z (no lookahead). Exits never gated.

## day_of_week_effect — gated vs ungated

| coin | cost | ungated tr | ungated net | ungated PF | ungated win% | gated tr | gated net | gated PF | gated win% | vetoed sig L/S | Δ net |
|------|------|-----------:|------------:|-----------:|-------------:|---------:|----------:|---------:|-----------:|---------------:|------:|
| BTC | taker 11bp | 76 | +$1,290.42 | 1.34 | 39.5 | 38 | −$878.14 | 0.58 | 28.9 | 19/20 | −$2,168.56 |
| BTC | maker 9bp | 76 | +$1,462.73 | 1.39 | 39.5 | 38 | −$805.12 | 0.61 | 28.9 | 19/20 | −$2,267.85 |
| ETH | taker 11bp | 76 | +$3,388.01 | 2.01 | 52.6 | 36 | +$871.49 | 1.55 | 41.7 | 21/20 | −$2,516.52 |
| ETH | maker 9bp | 76 | +$3,535.59 | 2.07 | 52.6 | 36 | +$931.69 | 1.59 | 41.7 | 21/20 | −$2,603.90 |
| HYPE | taker 11bp | 76 | +$1,487.99 | 1.39 | 39.5 | 35 | −$280.92 | 0.85 | 31.4 | 20/22 | −$1,768.90 |
| HYPE | maker 9bp | 76 | +$1,567.52 | 1.41 | 39.5 | 35 | −$250.17 | 0.87 | 31.4 | 20/22 | −$1,817.70 |
| **COMBINED** | **taker 11bp** | **228** | **+$6,166.41** | **1.56** | **43.9** | **109** | **−$287.57** | **0.95** | **33.9** | **60/62** | **−$6,453.98** |
| **COMBINED** | **maker 9bp** | **228** | **+$6,565.85** | **1.61** | **43.9** | **109** | **−$123.60** | **0.98** | **33.9** | **60/62** | **−$6,689.45** |

Veto split (combined, all coins): 27 warmup vetoes (NaN z, first 31
days: 15 long / 12 short) and 95 sign vetoes (45 long / 50 short).
Trade count falls 228 → 109 (−52%). The gate removes $7,552 of gross
profit (ungated gross $8,178 → gated $626) while saving only $1,099
in fees: **it vetoes the winning legs, not the losing ones.** Win rate
falls 10 points. The damage is on every coin and under both cost
models — not a fee artifact.

## hammer — gated vs ungated

| coin | cost | ungated tr | ungated net | ungated PF | ungated win% | gated tr | gated net | gated PF | gated win% | vetoed sig L/S | Δ net |
|------|------|-----------:|------------:|-----------:|-------------:|---------:|----------:|---------:|-----------:|---------------:|------:|
| BTC | taker 11bp | 37 | +$181.15 | 1.08 | 37.8 | 24 | −$159.62 | 0.90 | 33.3 | 14/3 | −$340.76 |
| BTC | maker 9bp | 37 | +$254.66 | 1.12 | 37.8 | 24 | −$114.99 | 0.92 | 33.3 | 14/3 | −$369.66 |
| ETH | taker 11bp | 41 | +$2,602.89 | 2.14 | 43.9 | 16 | +$1,513.68 | 2.72 | 43.8 | 24/6 | −$1,089.21 |
| ETH | maker 9bp | 41 | +$2,695.32 | 2.20 | 43.9 | 16 | +$1,548.12 | 2.79 | 43.8 | 24/6 | −$1,147.20 |
| HYPE | taker 11bp | 41 | +$721.14 | 1.37 | 43.9 | 19 | +$503.65 | 1.48 | 36.8 | 22/5 | −$217.49 |
| HYPE | maker 9bp | 41 | +$762.16 | 1.39 | 43.9 | 19 | +$522.16 | 1.51 | 36.8 | 22/5 | −$240.00 |
| **COMBINED** | **taker 11bp** | **119** | **+$3,505.18** | **1.55** | **42.0** | **59** | **+$1,857.71** | **1.53** | **37.3** | **60/14** | **−$1,647.47** |
| **COMBINED** | **maker 9bp** | **119** | **+$3,712.15** | **1.59** | **42.0** | **59** | **+$1,955.29** | **1.57** | **37.3** | **60/14** | **−$1,756.86** |

Veto split (combined): 13 warmup vetoes (10 long / 3 short) and 61
sign vetoes (50 long / 11 short). Trade count halves (119 → 59) with
PF essentially unchanged (1.55 → 1.53 taker, 1.59 → 1.57 maker) and
per-trade expectancy roughly flat ($29.46 → $31.49 taker): **the gate
cuts frequency without adding edge** — it removes winners and losers
in proportion. The one bright spot, hammer-ETH PF 2.14 → 2.72, is 16
trades and is offset by hammer-BTC going net-negative under the gate;
not a robust finding. Note the asymmetry: 60 of 74 vetoed hammer
signals are longs — on hammer-long days the aggregate vault flow z
was usually ≤ 0.

## Verdict: FAIL — do not ship the gate

* The daily cross-sectional top-wallet flow z has no usable
  directional information for these entries at the daily horizon.
  For `day_of_week_effect` it is actively harmful (turns +$6,166
  into −$288 at taker costs); for `hammer` it is a pure frequency
  cut (PF flat, dollars halved). Same conclusion under both cost
  models, on all three coins.
* This is consistent with the ledger's research review #7: flow
  imbalance predicts at seconds horizons; the daily cross-sectional
  version does not carry over to 1h-bar directional entries.
* Robustness check (not a tuned variant — a decomposition): if
  NaN-z warmup bars pass entries and only sign vetoes apply, gated
  dow is +$2,854 vs ungated +$6,166 (taker) and gated hammer
  +$2,486 vs +$3,505. The gate loses on sign vetoes alone; the
  verdict does not depend on the 31-day warmup.
* Do NOT tune the threshold (z > 0.5, asymmetric thresholds,
  per-coin thresholds, longer/shorter windows) to rescue this —
  that would be per-batch parameter optimization, banned by the
  ledger's stop-doing list, on a 347-trade sample.
* Side result (ungated, extended window through 2026-12-08): both
  registry winners stay green out-of-sample — dow +$6,166 (228
  trades, PF 1.56) vs batch 49's +$5,064; hammer +$3,505 (119
  trades, PF 1.55) vs batch 52's +$3,665. Forward validation holds.

Reproduce: `python3 strategies/wallet_flow_gate/run_backtest.py`
(live fetch, ~10 min) or `--use-cache` to reuse `daily_flows.json`.
Machine-readable numbers: `results.json`.
