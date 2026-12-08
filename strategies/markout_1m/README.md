# Markout Persistence on 1m Candles — the 60s gate, properly testable

Ledger experiment #2 (batch 59). Batches 57–58 could not
evaluate the 60s markout gate: Hyperliquid's public
`candleSnapshot` serves only the most recent ~5,000 1m
candles (~3.5 days), so their 10-day windows had zero 1m
coverage in W1. This unit closes the batch-58 open thread
("collect 1m candles live before re-running the markout
gate") by shrinking the windows to fit inside the retained
1m range — two adjacent 36h windows — and scoring signed
markouts at 1m / 5m / 10m horizons (60s / 300s / 600s) from
the 1m grid itself.

## Mechanism

For each fill, the signed markout at horizon Δ is

    markout_bp = side_sign × (mid(t + Δ) − px) / px × 10_000

where `side_sign` is +1 for a buy (Open Long / Close Short)
and −1 for a sell (Open Short / Close Long). Positive means
the price moved in the taker's favour after they traded —
the adverse-selection measure. Per wallet per window,
markouts are averaged weighted by fill notional (px × sz).
Signing is DIR-FIRST (batch-57 lesson): `dir` decides the
sign; Hyperliquid `side` ("B" = bid/buy, "A" = ask/sell) is
only a fallback. Never sign from `side` alone.

Persistence is the Spearman rank correlation of the wallets'
markout rankings between the two adjacent 36h windows
(W1 2026-12-05 12:00 → 2026-12-07 00:00 UTC,
W2 2026-12-07 00:00 → 2026-12-08 12:00 UTC), computed with
numpy only (no scipy). Gate: Spearman ρ > 0.3 with ≥ 8
qualifying wallets (≥ 10 fills in each window). Below 8
qualifying wallets the result is INCONCLUSIVE.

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
  taxonomy: leaderboard-PnL ranking selects for leverage and
  luck).

## What this package found (live run, 2026-12-08)

Retention verified live: a 10-day-back 1m request for BTC
returned exactly 5,000 bars, earliest 2026-12-05T03:02:59Z
(83.32h, 3.472 days, cap hit) — batch 57's "~3.5 days"
confirmed, not assumed.

The 60s gate is evaluable for the first time — and it
**passes**: rho = **+0.500**, n = 17. But the 300s horizon
fails (rho = +0.118) and the 600s horizon fails
(rho = −0.061) on the same wallets in the same windows.
**Verdict: technical PASS at 60s, NOT a robust persistence
signal — do not advance to slow-copy on this evidence.**
The 60s rho is partly a "worst stay worst" effect (Queen
[Bee], pakhom, Ultron, NMTD markout-negative in both
windows); only LB#33, LB#37 and LB#35 are markout-positive
in both windows at 60s. Full numbers: BACKTEST.md.

The 5m-grid proxy is validated again, this time against true
1m markouts at 600s: wallet-level Spearman 0.928 (n = 37
wallets), fill-level 0.850 (n = 329,743 fills) — the
measurement device is sound; the weak persistence at
300s/600s is in the wallets, not the grid.

The run also seeded the append-only 1m cache
(`data/candles_1m/`, git-ignored): BTC / ETH / HYPE,
4,998 bars each, contiguous, 2026-12-05T03:27:59Z →
2026-12-08T14:44:59Z. Daily `collect_1m.py` runs extend it
by ~1,440 bars/day per coin; after ~4 more days the gate can
be re-run on a second, non-overlapping window pair.

## Files

| File | What it is |
|---|---|
| `fetch_1m.py` | 1m retention probe + 1m candle fetch (reuses `markout_scorer.fetch` `api_post` / `CandleCache`) |
| `markout.py` | Signed-markout scoring at 60s/300s/600s from one 1m grid (reuses `markout_scorer.markout` math, dir-first signing) |
| `persistence.py` | Spearman (numpy only), qualification, gate verdict (wraps `markout_scorer.persistence`) |
| `run_markout.py` | End-to-end live run; run from repo root: `python3 -m strategies.markout_1m.run_markout` |
| `test_markout_1m.py` | 23 unit tests, no network (all HTTP mocked) |
| `results.json` | Machine-readable output of the live run |
| `BACKTEST.md` | The real numbers from the live run |
| `CALIBRATION.md` | Windows, horizons, thresholds fixed a priori, limitations |

`scripts/collect_1m.py` (repo root) appends new 1m bars for
BTC/ETH/HYPE into `data/candles_1m/` (git-ignored local
cache); safe to re-run (dedup on `T`, only closed minutes,
only newer bars).

## Running it

```bash
python3 -m strategies.markout_1m.run_markout --timebox-minutes 25 --top-leaderboard 40
python3 scripts/collect_1m.py
python3 -m unittest discover -s strategies/markout_1m -t .
```

Imports: stdlib + numpy (via the `markout_scorer` /
`markout_universe` imports) only — no pandas, so nothing
pandas-version-sensitive. Never imports `hyperliquid/` or
`paper/`. Tests never touch the network.
