# fade_v3 — Backtest

**Run:** 2026-12-08, `python3 -m strategies.fade_v3.run_backtest
--cache-dir /tmp/fade_v3_cache` from the repo root.
**Data:** live Hyperliquid `userFillsByTime` (time-paged, 30-day
chunks, 0.5s between calls, per-wallet call budget 120),
**276,038 raw fills across 55 wallets** (217,736 in the screen
window) + 6,687 sim-window fills for gate-B passers; local 1h candles
`data/candles/{BTC,ETH,HYPE}_1h.csv`, 6,448 / 6,448 / 6,446 bars,
2026-03-14 22:00 → 2026-12-08 13:00 UTC; paged 15m candles
BTC 5,004 / ETH 5,004 / HYPE 5,011 bars, 2026-10-17 09:30 →
2026-12-08 14:00 UTC; 5m candles BTC 5,012 / ETH 5,011 /
HYPE 5,031 bars, 2026-11-21 02:50 → 2026-12-08 14:00 UTC
(validation only).
**Screening window:** 2026-08-20 14:00 → 2026-11-18 14:00 UTC
(90 days). **Markout window:** 2026-10-17 09:30 → 2026-11-18
14:00 UTC (the 15m-available window — see below).
**Simulation window:** 2026-11-18 14:00 → 2026-12-08 14:00 UTC.
**Costs:** maker fee 0.015%/side on filled legs; 0.1% adverse
slippage cap on fill prices (see CALIBRATION.md).
**Sizing:** fixed $500 notional per faded trade (half size).
**Caps:** max 50 open lots book-wide; max 25% of faded trades from
any single wallet.

## Verdict: FAIL — 37 faded trades, gate needs ≥100

The faded book is net-positive (+$37.07, PF 1.23, expectancy
+$1.00/trade) but on **37 trades** — far below the 100-trade gate —
and it is a **single-wallet book**: the only eligible wallet is
winning-fortunes, so ex-top-wallet net is $0.00. The headline leg
(net > 0) passes; the trade-count leg and the ex-top-wallet leg
both fail. Honest FAIL, no graduation, no ambiguity about why:

1. **One eligible wallet, and it is thin.** winning-fortunes
   (a vault — the first vault ever to pass the dual gate) is the
   only wallet that is both bottom-decile markout and
   net-PnL-negative. Its gate-A pass rests on **20 scored fills**
   in the markout window (the floor is 10). Its sim window
   produced only 49 BTC/ETH/HYPE fills (242 of its 291 sim fills
   are in coins without candle coverage and cannot be faded), so
   the book opened 26 fade lots and closed 37 trades.
2. **The volume-ranked universe mostly does not trade in the
   screen window.** 21 of the 40 top-by-month-volume leaderboard
   wallets have **0 fills** in the 90-day screen (Aug 20 → Nov 18)
   — their month volume sits after the screen end, or on venues /
   sub-accounts the fill endpoint does not see. Only 20 of 54
   screened wallets are markout-scored at all (34 unscored), so
   the bottom decile is computed over a vault-heavy 20-wallet set
   and the threshold (−0.001593) is far less negative than
   batch 58's (−0.006666 over 35 scored wallets). The decile
   admits 2 wallets (Aaroh, winning-fortunes); Aaroh is
   net-positive (+$4,145) and fails gate B.
3. **The caps never bound — there was nothing to cap.** Peak open
   lots 8 (cap 50), 0 entries capped on either cap, 0 skipped
   exits, 0 position mismatches. The caps are implemented and
   tested (see `test_fade_v3.py`), but this run's book was too
   small to exercise them. The 50-lot cap would have bound hard
   on batch 58's book (220 open lots); it binds on nothing here.
4. **Validation is inconclusive.** 15m-vs-5m markout ranks agree
   perfectly (Spearman ρ = 1.00) but over only **3 wallets** —
   the only gate-B passers with ≥10 scored fills on both grids.
   Magnitudes differ (winning-fortunes −0.00020 on 15m vs
   −0.00084 on 5m). Do not cite ρ = 1.00 as validation; n=3
   validates nothing.

What the run DOES establish: the non-overlapping design works
end-to-end (screen ends exactly at sim start, sim fills fetched
separately, no screening input from the sim window), the capped
book runs correctly on live data, and a vault can pass the dual
gate — winning-fortunes is markout-negative (−0.00294 at 15min,
−0.00230 at 30min) and net-negative (−$24,365 over 90 days) on
dir-corrected signs. The fade thesis itself remains untested at
any meaningful sample size: 37 trades is not a book.

## Screening table (90d PnL, 15m-window markouts)

Markout = notional-weighted signed markout at 15min (primary) /
30min from **15m candles** (price = open of the first 15m bar at or
after t + horizon; effective horizon 15–30min / 30–45min).
Bottom-decile thresholds: **15min −0.001593, 30min −0.001818**
(20/54 wallets scored). Net PnL = Σ closedPnl − Σ fees over all
fills in the 90-day window. Median hold = median FIFO round-trip
hold. Gate counts: **A alone (15min) 2, A alone (30min) 2,
B alone 12, BOTH 1 (30min: 1)**.

| wallet | src | fills | markout 15m | markout 30m | A | net PnL | B | median hold | floors | ELIG |
|---|---|---|---|---|---|---|---|---|---|---|
| Aaroh | vault | 2344 | -0.00217 | -0.00119 | PASS | $4,145 | fail | 27.3h | PASS | no |
| GeorgV Copytrading | vault | 868 | -0.00021 | -0.00085 | fail | $2,685 | fail | 47.6h | PASS | no |
| Queen [Bee] | vault | 4867 | -0.00139 | -0.00475 | fail | $1,400 | fail | 6.8h | PASS | no |
| Kairos Fi | vault | 10601 | -0.00077 | -0.00089 | fail | $5,458 | fail | 31.1h | PASS | no |
| AIQuantPulse | vault | 29097 | 0.00040 | -0.00078 | fail | $57,746 | fail | 67.8h | PASS | no |
| V3 momentum | vault | 8078 | 0.00043 | 0.00027 | fail | $-5,283 | PASS | 5.6h | PASS | no |
| songer1993.hl | vault | 7150 | -0.00043 | -0.00053 | fail | $18,838 | fail | 13.2h | PASS | no |
| winning-fortunes | vault | 3908 | -0.00294 | -0.00230 | PASS | $-24,365 | PASS | 63.9h | PASS | YES |
| Apex Strategy | vault | 1590 | -0.00041 | -0.00014 | fail | $894 | fail | 141.6h | PASS | no |
| pakhom | vault | 7214 | -0.00055 | -0.00067 | fail | $-5,040 | PASS | 37.4h | PASS | no |
| Aquila Chrysaetos | vault | 789 | -0.00153 | -0.00176 | fail | $42,490 | fail | 24.8h | PASS | no |
| Vapor Vault | vault | 482 | unscored | unscored | fail | $198 | fail | 17.8h | PASS | no |
| Black Ops | vault | 5768 | 0.00003 | 0.00002 | fail | $92,333 | fail | 105.0h | PASS | no |
| Ultron | vault | 1597 | 0.00096 | 0.00051 | fail | $71,394 | fail | 91.0h | PASS | no |
| 69 Jump Street | vault | 1841 | 0.00008 | -0.00042 | fail | $20,663 | fail | 65.9h | PASS | no |
| LB#1 0x85ecf584 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#2 0xf5d81a13 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#3 0x399965e1 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#4 0x7839e2f2 | leaderboard | 769 | unscored | unscored | fail | $-2,526 | PASS | 692.8h | PASS | no |
| LB#5 0x8c625ff5 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#6 0x87f9cd15 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#7 0xdf9ea6ec | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#8 0xff4cd382 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#9 0xc926ddba | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#10 0xecb63caa | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| beatmaker1@proton.me | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| Oven Knight | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#14 0xfc667adb | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#15 0x04889bbf | leaderboard | 15794 | 0.00024 | 0.00068 | fail | $1,032,420 | fail | 4.6h | PASS | no |
| LB#16 0xeeb56331 | leaderboard | 39 | unscored | unscored | fail | $-419 | PASS | none | fail | no |
| LB#17 0xe4c6ae25 | leaderboard | 68 | unscored | unscored | fail | $-8 | PASS | 0.0h | fail | no |
| LB#18 0xe357fa9f | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#19 0xf84d8d38 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#20 0x6355f7cf | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| NMTD -Thank you Jeff | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#22 0x31dea251 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#23 0xa764f11b | leaderboard | 57527 | 0.00030 | -0.00020 | fail | $-902,546 | PASS | 0.9h | fail | no |
| LB#24 0xbeccae9f | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#25 0x04dbde5c | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#26 0x933ad14e | leaderboard | 10728 | unscored | unscored | fail | $-1,281 | PASS | 0.1h | fail | no |
| LB#27 0x862dd8e6 | leaderboard | 77 | -0.00087 | -0.00087 | fail | $-33 | PASS | 0.0h | fail | no |
| LB#28 0x57dd78cd | leaderboard | 1 | unscored | unscored | fail | $-0 | PASS | none | fail | no |
| LB#29 0x856c3503 | leaderboard | 9264 | -0.00029 | -0.00097 | fail | $150,043 | fail | 229.2h | PASS | no |
| LB#30 0xad8be12a | leaderboard | 10 | unscored | unscored | fail | $-0 | PASS | none | fail | no |
| LB#31 0xf71ab4e4 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#32 0xfc27136e | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#33 0xdcb45a89 | leaderboard | 26574 | 0.00069 | -0.00055 | fail | $-2,712,866 | PASS | 5.4h | PASS | no |
| BobbyBigSize | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#35 0xb07856eb | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#36 0x3bcae23e | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#37 0xf58b673c | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#38 0xe4baa9cd | leaderboard | 10690 | 0.00009 | 0.00004 | fail | $182 | fail | 0.3h | fail | no |
| LB#39 0xdcac85ec | leaderboard | 1 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#40 0xc179e039 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |

## What the table says about the dual gate

* **Gate A passers (2):** winning-fortunes (−0.00294) and Aaroh
  (−0.00217). Aaroh is net-positive (+$4,145), so it fails B.
  At 30min the passers are winning-fortunes (−0.00230) and
  Queen [Bee] (−0.00475, net-positive +$1,400) — the 15min and
  30min gates agree on the single eligible wallet.
* **Gate B passers (12):** only 3 are markout-scored
  (winning-fortunes, V3 momentum +0.00043, pakhom −0.00055).
  The other 9 are unscored (no BTC/ETH/HYPE fills with ≥10
  scored fills in the 15m window) and can never pass the dual
  gate as constructed. The overtrader trap is thin this run:
  the two biggest 90-day losers (LB#33 −$2,712,866,
  LB#23 −$902,546, both partial — see below) are markout-positive
  at 15min (+0.00069, +0.00030), i.e. good entries, bad overall.
* **Floors bind for 8 wallets:** 5 with no closed round trip at
  all (median hold none — LB#16, LB#28, LB#30, plus the 0-fill
  wallets), LB#17 and LB#27 with 0.0h median holds (sub-1h
  churn — the floor doing its job), and LB#23 at 0.9h.
* **20/54 wallets unscored** — 21 leaderboard wallets have 0
  fills in the screen window at all, and the rest of the unscored
  set is altcoin-only flow or inactive since October (Vapor Vault
  482 fills, last activity in the markout window only).
* **The decile is fragile at n=20.** With 20 scored wallets the
  bottom decile admits exactly 2; one wallet entering or leaving
  the scored set moves the threshold materially. Batch 58's
  threshold (−0.006666, n=35) and this run's (−0.001593, n=20)
  are not comparable numbers — they are ranks over different
  universes.

## Markout validation (15m-derived vs 5m-derived)

Window 2026-11-21 02:50 → 2026-12-08 14:00 UTC (the only window
where 5m candles exist: BTC/ETH/HYPE 5,011–5,031 5m bars each).
Same sim-window fills, same 15min horizon, two price sources:

**Spearman ρ (15m vs 5m rank): 1.00 over 3 wallets.** The three
scored wallets rank identically on both grids, but n=3 is too
thin to validate the 15m grid — magnitudes disagree
(winning-fortunes −0.00020 on 15m vs −0.00084 on 5m; V3 momentum
+0.00098 vs +0.00050; pakhom −0.00147 vs −0.00121). The other 7
gate-B passers have <10 scored fills on one or both grids. The
validation is INCONCLUSIVE; the 15m markouts are used
unvalidated, and the eligible wallet's gate-A pass (20 scored
fills) should be read with that in mind.

| wallet | 15m 15m-grid | 15m 5m-grid | n |
|---|---|---|---|
| V3 momentum | +0.00098 | +0.00050 | 46 |
| winning-fortunes | -0.00020 | -0.00084 | 49 |
| pakhom | -0.00147 | -0.00121 | 637 |

## Fade book

| | |
|---|---|
| Eligible wallets | 1 (winning-fortunes) |
| Faded trades | 37 (gate needs ≥100) |
| Win rate / PF / expectancy | 48.6% / 1.23 / +$1.00 per trade |
| Gross / fees / net | +$40.82 / $3.74 / **+$37.07** |
| Missed entries | 5 / 31 attempted (16.1%) |
| Skipped exits (leader closed a pre-window / missed position) | 0 |
| Capped entries (open lots / wallet share) | 0 / 0 |
| Open lots at window end | 1 ($500 notional, unrealised −$10.33) |
| Peak open lots | 8 (cap 50) |
| Position mismatches | 0 |
| Ex-top-wallet net | $0.00 (single-wallet book — removing winning-fortunes leaves 0 trades) |

Per wallet:

| wallet | trades | win | PF | gross | fees | net | missed | open lots (unreal.) |
|---|---|---|---|---|---|---|---|---|
| winning-fortunes | 37 | 48.6% | 1.23 | +$40.82 | $3.74 | **+$37.07** | 5/31 | 1 (−$10.33) |

Notes:

* **winning-fortunes** (sim fills: 291 total, 242 in coins
  without candle coverage — skipped) is the whole book: 26 fade
  lots opened, 37 closed trades (some lots closed in multiple
  partial takes). Its 63.9h median hold is well inside the 20-day
  window, so unlike batch 58 the closed-trade PnL is not a small
  slice of a much larger open exposure — the book ends with 1
  open lot, not 220.
* The 37 trades are net-positive but the sample is far too small
  to call an edge: at this size the gate's 100-trade floor is
  doing exactly what it is for.

## Data completeness

* Time-paged fetch recovered the full screen window for 54/55
  wallets: cross-check vs plain `userFills` (most recent 2,000):
  **0 missing fills for every usable wallet**. (For hyperactive
  wallets — AIQuantPulse, songer1993.hl, pakhom — the plain
  `userFills` 2,000 are all after the screen end, so 0 fall
  in-window; the paged fetch is the complete source there.)
* **LB#11 0x1f250df5: UNUSABLE** — hit the 120-call budget with
  58,302 partial fills (the most active wallet in the universe;
  markout_universe also flagged it truncated). Its 90-day PnL is
  unknown; it cannot be screened, and no verdict depends on it.
* **3 wallets truncated** (a chunk returned exactly 2,000 fills
  with span ≤ 1h): LB#15 0x04889bbf, LB#23 0xa764f11b,
  LB#33 0xdcb45a89. Their 90-day PnLs are partial. None is
  eligible (LB#15 fails B by +$1,032,420; LB#23 fails the floors
  at 0.9h median hold and A; LB#33 fails A at +0.00069 vs the
  −0.001593 threshold), so no eligibility verdict depends on a
  truncated wallet. LB#23 and LB#33 also blew the sim-fetch
  budget (59,820 and 64,814 partial fills) — their sim fills are
  unavailable, but neither is eligible, so the book is unaffected.
* All 55 wallets were attempted inside the 25-minute screen
  timebox; 0 not-attempted. Sim fetch for the 12 gate-B passers
  completed inside its 10-minute timebox (10 usable, 2 unusable
  as above).
* Markout coverage: 20/54 wallets scored (min 20 scored fills,
  winning-fortunes). The 15m window (Oct 17 → Nov 18) is short,
  so wallets inactive in that window are unscored even with
  thousands of 90-day fills — and 21 leaderboard wallets have
  zero fills in the screen window at all.

## Caveats (do not skip)

1. **Non-overlap is real this time.** The screen (Aug 20 →
   Nov 18) ends exactly at the sim start (Nov 18 14:00 UTC);
   sim fills were fetched in a separate pass. The batch-58
   in-sample caveat does not apply to this run.
2. **Volume-ranked discovery is a poor screen-window match.**
   Ranking the leaderboard by month volume selects wallets whose
   activity sits after the screen window (21/40 with 0 screen
   fills). A volume ranking over the SCREEN window itself — or
   the worst-PnL discovery batch 58 used — would screen more
   wallets. The gate never saw leaderboard volume; the failure
   is coverage, not selection bias in the verdict.
3. **The decile threshold is universe-dependent.** −0.001593
   here vs −0.006666 in batch 58: different scored sets (20 vs
   35), different horizons (15min vs 10min), different grids
   (15m vs 5m). Do not compare thresholds across batches; compare
   eligible sets and books.
4. **One-wallet book, 37 trades.** The gate fails on trade count
   and on ex-top-wallet net. The +$37.07 is a scratch, not a
   print — do not graduate fade_v3 to forward paper on it.
5. **Caps untested by this run.** The 50-lot cap and 25%-share
   cap are implemented and unit-tested (27 tests), but the live
   book peaked at 8 open lots with a single wallet, so neither
   cap bound. The next iteration needs a book big enough to
   exercise them — or a synthetic live-data replay that does.
6. **Validation is n=3.** The 15m markout grid is effectively
   unvalidated at this sample size. A 1m/5m candle archive (or
   live collection) is still the fix.
7. **Net PnL is realised-only.** Σ closedPnl − Σ fees excludes
   unrealised PnL on positions still open at Dec 8 14:00 UTC.
