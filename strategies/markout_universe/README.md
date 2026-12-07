# Markout Universe — expand the wallet universe, re-test persistence

Ledger experiment #2 (batch 58). Batch 57's `markout_scorer`
was INCONCLUSIVE on a 15-vault sample: only n=10 wallets
qualified, 10min rho=0.309 (marginal pass), 15min rho=0.261
(fail), 60s unevaluable (1m candle retention ~3.5 days). This
unit expands the universe and re-tests properly: all public vault
leaders PLUS the top 80 leaderboard wallets by 30-day volume,
two adjacent 10-day windows shifted one day forward, horizons
10min / 15min / 60min from paged 5m candles, with the 5m-derived
markouts validated against 1m-derived markouts on the overlap.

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
(W1 2026-11-17 → 2026-11-27, W2 2026-11-27 → 2026-12-07, both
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
  taxonomy: leaderboard-PnL ranking selects for leverage and
  luck).
- Leaderboard data: the leaderboard is NOT an `/info` request
  type (`{"type": "leaderboard"}` returns 422). The app loads a
  public static JSON file,
  `https://stats-data.hyperliquid.xyz/Mainnet/leaderboard`
  (~39 MB, 47,514 rows on 2026-12-07), each row with
  `ethAddress`, `accountValue`, `displayName`, and
  `windowPerformances` (pnl/roi/vlm for day/week/month/allTime).

## What this package found (live run, 2026-12-07)

The expanded universe did NOT deliver >= 50 qualifying wallets:
56 of 95 wallets were attempted (25-min fetch timebox), 506,559
fills recovered across 236 coins, but only **15 wallets**
qualify (11 vaults + 4 leaderboard). Leaderboard wallets are
mostly single-window traders (28 of 56 attempted traded in
exactly one window; 11 more had zero fills in both windows,
including the top wallet by month volume), and 4 truncated
wallets lost a whole window to the shared chunk budget (a fetch
flaw documented in CALIBRATION.md, not real inactivity).

Persistence, n=15 at every horizon:

| Horizon | rho | Verdict |
|---|---|---|
| 10min | **+0.321** | PASS (marginal — 0.021 above the gate) |
| 15min | **+0.086** | FAIL |
| 60min | **-0.136** | FAIL |

The 60s gate itself remains unevaluable (1m candles do not reach
W1); no 10s number is reported. **Verdict: technical PASS at
10min, FAIL at 15min and 60min — no robust persistence.** The
three horizons disagree, sign flips between windows are common
(Apex, GeorgV, LB#29, V3, pakhom, songer1993.hl, Queen [Bee] all
flip at one or more horizons), and the 10min rho barely moved
from batch 57's 0.309 (n=10) to 0.321 (n=15) while the 15min rho
fell from 0.261 to 0.086. Do not advance to slow-copy on this
evidence. The copy thesis stays on probation.

The 5m-grid proxy itself is validated: on the W2 overlap,
5m-derived vs 1m-derived markouts agree with wallet-level
Spearman 0.771 (10min), 0.965 (15min), 0.980 (60min) over
n=38 wallets and ~340k fills — the measurement device is sound;
the weak persistence is in the wallets, not the grid. Full
numbers: BACKTEST.md.

## Files

| File | What it is |
|---|---|
| `fetch.py` | Universe build (vaults + leaderboard file) + time-paged `userFillsByTime` fills with subdivision, chunk budget, timebox |
| `score.py` | Scoring wrapper (reuses `markout_scorer.markout` math) at 600/900/3600s + 5m-vs-1m proxy validation |
| `run_markout.py` | End-to-end live run; run from repo root: `python3 -m strategies.markout_universe.run_markout` |
| `test_markout_universe.py` | 21 unit tests, no network (all HTTP mocked) |
| `results.json` | Machine-readable output of the live run |
| `BACKTEST.md` | The real numbers from the live run |
| `CALIBRATION.md` | Windows, horizons, candle paging, proxy validation, limitations |
| `README.md` | This file |

## Running it

```bash
python3 -m strategies.markout_universe.run_markout --timebox-minutes 25 --top-leaderboard 80
python3 -m unittest discover -s strategies/markout_universe -t .
```

Imports: stdlib + numpy + the `markout_scorer` package only (no
pandas — nothing pandas-version-sensitive here). Never imports
`hyperliquid/` or `paper/`. Tests never touch the network.
