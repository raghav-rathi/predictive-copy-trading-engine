# Markout Scorer — rank wallets by execution skill, not leaderboard PnL

Ledger experiment #2 (batch 57). Replicates the wallet-skill
persistence result on live Hyperliquid data: wallets ranked by
notional-weighted signed markout keep their ranking across
adjacent 10-day windows.

## Mechanism

For each fill, the signed markout at horizon Δ is

    markout_bp = side_sign × (mid(t + Δ) − px) / px × 10_000

where `side_sign` is +1 for a buy (Open Long / Close Short) and
−1 for a sell (Open Short / Close Long). Positive means the price
moved in the taker's favour after they traded — the
adverse-selection measure. Per wallet per window, markouts are
averaged weighted by fill notional (px × sz).

Each wallet is also scored on net-of-fee PnL (Σ closedPnl − fee
over fills in the window) and max drawdown of the cumulative-PnL
curve (fills-only approximation — see CALIBRATION.md).

Persistence is the Spearman rank correlation of the wallets'
markout rankings between the two adjacent 10-day windows
(W1 2026-11-16 → 2026-11-26, W2 2026-11-26 → 2026-12-06, both
ending 14:00 UTC), computed with numpy only (no scipy). Gate:
Spearman ρ > 0.3 with ≥ 8 qualifying wallets (≥ 10 fills in each
window). Below 8 qualifying wallets the result is INCONCLUSIVE.

## Sources

- Zhai, "Public Trader Identity: Adverse Selection and Return
  Predictability" (Baruch, Aug 2026):
  https://arxiv.org/pdf/2608.04373v2.pdf — wallets ranked by
  notional-weighted 10s markout of aggressive orders retain
  ranking across adjacent 10-day windows (Spearman ρ ≈ 0.52);
  top wallets show ~+3.1bp markouts.
- Counterpoint — QuantumFlow, "Hyperliquid whale tracking":
  https://quantumflow.tech/learn/hyperliquid-whale-tracking/ —
  copying leaderboard top-100 wallets by past profit lost 13.6%
  after fees over 14 months. This is why this scorer ranks by
  MARKOUT, not leaderboard PnL (see the ledger's failure
  taxonomy: leaderboard-PnL ranking selects for leverage and luck).

## What this package found (live run, 2026-12-06)

The 60s gate could NOT be evaluated: Hyperliquid's public
`candleSnapshot` serves only the most recent ~5,000 candles per
interval, so 1m candles reach back only ~3.5 days — W1 has zero
60s coverage (n = 0 wallets). Gate verdict: **INCONCLUSIVE**
(data availability, not sample size).

At coarser horizons the persistence question does get an answer,
and it is weak: 10min markouts (5m candles) ρ = 0.309, n = 10 —
a marginal PASS just above the 0.3 gate, on partial W1 coverage;
15min markouts (15m candles, full coverage both windows)
ρ = 0.261, n = 10 — FAIL. Neither is close to Zhai's ρ ≈ 0.52,
and the two horizons disagree with each other. On this 15-vault
sample there is no robust persistence signal. Do not advance to
slow-copy on this evidence alone. Full numbers: BACKTEST.md.

## Files

| File | What it is |
|---|---|
| `fetch.py` | Live Hyperliquid fetching: `userFills`, `candleSnapshot`, `CandleCache` (retention-aware) |
| `markout.py` | Signed-markout math, net PnL, max drawdown, wallet scoring |
| `persistence.py` | Spearman (numpy only), qualification, gate verdict |
| `run_markout.py` | End-to-end live run; run from repo root: `python3 -m strategies.markout_scorer.run_markout` |
| `test_markout_scorer.py` | 37 unit tests, no network (all HTTP mocked) |
| `results.json` | Machine-readable output of the live run |
| `BACKTEST.md` | The real numbers from the live run |
| `CALIBRATION.md` | Windows, horizons, thresholds, limitations |

## Running it

```bash
python3 -m strategies.markout_scorer.run_markout --timebox-minutes 25
python3 -m unittest discover -s strategies/markout_scorer -t .
```

Imports: stdlib + numpy + pandas only. Never imports
`hyperliquid/` or `paper/`. Tests never touch the network.
