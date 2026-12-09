# Markout Persistence v2 — the 60s gate on an expanded universe

Ledger experiment #2 (batch 60). Batch 59's `markout_1m` passed
the 60s gate (Spearman rho = +0.500, n = 17) on two adjacent 36h
windows — but on a 55-wallet universe, with the 300s/600s
horizons failing on the same wallets. This unit asks whether
the 60s pass replicates at larger n: a 95-wallet universe (15
vaults + top-80 leaderboard by 30-day volume) over two adjacent
10-day windows (Nov 19 → Nov 29, Nov 29 → Dec 9, ending
2026-12-09 14:00 UTC), scoring signed markouts at 60s / 300s /
600s.

## The data-reality constraint (read first)

The 1m archive (`data/candles_1m/`, BTC/ETH/HYPE) starts Dec 5
03:27 UTC, and live 1m retention reaches back only ~3.5 days.
So the 60s horizon has **zero coverage in W1 (Nov 19–29)** —
60s persistence across the specified 10-day pair is
INCONCLUSIVE by construction, not by evidence. The run answers
the replication question honestly instead: it re-runs the gate
on the archive-span split (R1 Dec 5 03:28 → Dec 7 08:44, R2
Dec 7 08:44 → Dec 9 14:00 UTC), two adjacent ~53h windows where
the 60s horizon has coverage in both halves, with a target of
n ≥ 30 qualifying wallets. The 300s/600s horizons use the live
5m grid (servable from ~Nov 22), so W1's first ~3 days have no
5m coverage either — every number is reported with its coverage.

## Mechanism

For each fill, the signed markout at horizon Δ is

    markout_bp = side_sign × (mid(t + Δ) − px) / px × 10_000

where `side_sign` is +1 for a buy (Open Long / Close Short)
and −1 for a sell (Open Short / Close Long). Positive means
the price moved in the taker's favour after they traded.
Per wallet per window, markouts are averaged weighted by fill
notional (px × sz). Signing is DIR-FIRST (batch-57 lesson):
`dir` decides the sign; Hyperliquid `side` ("B" = bid/buy,
"A" = ask/sell) is only a fallback. Never sign from `side`
alone.

Persistence is the Spearman rank correlation of the wallets'
markout rankings between two adjacent windows, computed with
numpy only (no scipy). Gate: Spearman ρ > 0.3 with ≥ 8
qualifying wallets (≥ 10 fills in each window). Below 8
qualifying wallets the result is INCONCLUSIVE.

## Price grids

- **60s**: local 1m archive for BTC/ETH/HYPE (Dec 5 03:27 →
  Dec 9 14:27 UTC, 6,420 bars each, 0 gaps — verified at run
  start) with a live 1m cache fallback for other coins (live
  retention ~Dec 6 → now). Archive-first: a coin in the archive
  never hits the network for its 60s price.
- **300s/600s**: live 5m cache (servable from ~Nov 22).

## What this package found (live run, 2026-12-09)

See BACKTEST.md for the real numbers. Headline: **FAIL — the batch-59
60s pass (ρ +0.500, n=17) does not replicate.** Replication split
60s ρ +0.191, n=16 (gate 0.3, target n ≥ 30); 10-day 60s
INCONCLUSIVE by construction (no W1 1m grid — archive starts Dec 5);
10-day 300s ρ +0.045 and 600s ρ +0.177 (n=22), both FAIL. The only
PASS is 300s on the replication split (ρ +0.503, n=16, 2.2-day
halves). 665,220 fills across 69 wallets; 1m retention 3.472d.
Transport: curl replaced urllib (urllib truncates large responses in
this environment); leaderboard fetched live via curl (47,892 rows).

## Sources

- Zhai, "Public Trader Identity: Adverse Selection and Return
  Predictability" (Baruch, Aug 2026):
  https://arxiv.org/pdf/2608.04373v2.pdf — wallets ranked by
  notional-weighted 10s markout retain ranking across adjacent
  10-day windows (Spearman ρ ≈ 0.52); top wallets show ~+3.1bp
  markouts.
- Batch-59 `markout_1m` (same horizons, 36h windows, 55
  wallets): 60s rho +0.500 (n=17) PASS, 300s +0.118 FAIL,
  600s −0.061 FAIL; 1m retention 3.47 days verified live.

## Files

| File | What it is |
|---|---|
| `archive.py` | Local 1m archive loader + price lookup (same bisect convention as `CandleCache`), contiguity check |
| `markout.py` | Signed-markout scoring at 60s/300s/600s (re-export of `markout_1m.markout` — same math, comparable numbers) |
| `persistence.py` | Spearman (numpy only), qualification, gate verdict (re-export of `markout_1m.persistence`) |
| `run_markout_v2.py` | End-to-end live run; run from repo root: `python3 -m strategies.markout_v2.run_markout_v2` |
| `test_markout_v2.py` | 21 unit tests, no network (synthetic archive/prices) |
| `results.json` | Machine-readable output of the live run |
| `BACKTEST.md` | The real numbers from the live run |
| `CALIBRATION.md` | Windows, horizons, thresholds fixed a priori, limitations |

## Running it

```bash
python3 -m strategies.markout_v2.run_markout_v2 --timebox-minutes 45 --top-leaderboard 80
python3 scripts/collect_1m.py
python3 -m unittest discover -s strategies/markout_v2 -t .
```

Imports: stdlib + numpy (via the `markout_scorer` /
`markout_universe` imports) only — no pandas, so nothing
pandas-version-sensitive. Never imports `hyperliquid/` or
`paper/`. Tests never touch the network.
