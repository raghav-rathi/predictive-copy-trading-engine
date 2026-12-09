# markout_v2 — BACKTEST (batch 60, 2026-12-09)

## Question

Does the batch-59 60s markout persistence pass (Spearman ρ +0.500, n=17)
replicate on an expanded universe (15 vaults + top-80 leaderboard by 30d
volume = 95 wallets) at larger n? And does markout rank persist at all
across adjacent 10-day windows at 60s / 300s / 600s?

## Windows and data

| Window | Range (UTC) | Fills fetched |
|---|---|---|
| W1 | 2026-11-19 14:00 → 2026-11-29 14:00 | 237,455 |
| W2 | 2026-11-29 14:00 → 2026-12-09 14:00 | 427,765 |
| R1 (replication split) | 2026-12-05 03:28 → 2026-12-07 08:44 | 79,259 |
| R2 (replication split) | 2026-12-07 08:44 → 2026-12-09 14:00 | 220,474 |

Total fills fetched: **665,220** across 69 wallets attempted (95 in the
universe; 26 wallets LB#55–LB#80 never started — the 45-minute fetch
timebox expired at LB#54). 227 coins traded in the windows.

- **60s grid**: local 1m archive `data/candles_1m/<COIN>_1m.ndjson`
  (BTC/ETH/HYPE only), 6,441 bars each at run start (Dec 5 03:27:59 →
  Dec 9 14:47:59 UTC, 0 gaps), extended by the run to 6,597 bars
  (→ Dec 9 17:23:59 UTC, +156 bars/coin). Live 1m cache fallback for
  other coins.
- **300s / 600s grid**: live 5m candle cache (servable from ~Nov 22;
  W1's first ~3 days lack 5m coverage — see coverage below).
- **1m retention** (live probe, BTC): 3.472 days, 5,000-bar cap hit,
  earliest bar Dec 6 04:14:59 UTC. Unchanged from batch 59 (3.47d).
- **Signing**: dir-first (`dir` "Close Long"/"Open Short" = sell, etc.);
  never from `side` "A"/"B" alone (batch-57 fade bug).
- **Cost model**: none applied — markouts are gross signed price moves
  in bp; the copy/fade books apply the fee models, not this unit.
- **Run**: attempt 1 of 2, elapsed 6,751.2 s (1h52m31s), exit 0.
  Attempt 1 cleared the data-quality bar (80 leaderboard wallets,
  665,220 fills ≥ 50,000), so no second attempt ran.

## Transport (the story of this run)

The Hyperliquid endpoints truncate large responses under Python's
urllib in this environment (`http.client.IncompleteRead`): the 39 MB
leaderboard file failed at 33.9/39 MB, `userFillsByTime` responses
(~700 KB) failed, and ~500 KB `candleSnapshot` responses failed.
The shared `api_post` retries 429/5xx/drops but NOT `IncompleteRead`.

Verified 2026-12-09: the SAME `userFillsByTime` request that truncates
under urllib completes in 1.3 s via curl (HTTP 200, 437,897 bytes,
1,206 fills) — the truncation is in the urllib path, not the server.
This unit therefore routes all live calls through a curl transport
(`strategies/markout_v2/resilient.py: curl_api_post`, process-local
shim; no shared file modified). The leaderboard was fetched
**live via curl** (47,892 rows) after the urllib download failed.

Consequences that still show in the data:

- **11 wallets hit the 120 s per-wallet fetch budget** and returned
  partial fills: LB#11 (30,642), LB#15 (36,370), NMTD (34,037),
  LB#24 (30,318), LB#32 (31,693), LB#33 (32,443), LB#38 (29,053
  in W1), LB#44 (32,971), LB#48 (17,477), LB#50 (31,163), LB#51
  (26,869). Their fills skew to the EARLY part of the 20-day range
  (left-first subdivision), so most have W1 fills but little or no W2
  data and drop out of persistence. LB#54 timed out with 0 fills.
- **26 wallets (LB#55–LB#80) never attempted** — the 45-minute fetch
  timebox expired. They are recorded as `not_attempted`, not as zeros.
- **Re-query check (batch-59 time-variance finding)**: 24h slices
  re-queried twice for LB#47, LB#29, Auros — counts identical both
  times (1,317 / 1,088 / 863). **Stable this run**; no variance
  observed. Fill counts are still treated as lower bounds.
- **Zero-fill suspect**: LB#10 (batch-59: 12 fills; now 0) — in run 4
  it returned 2,000 fills, in run 5 it returned 0. Same wallet, same
  range, different counts across attempts: the time-variance finding
  is ALIVE at the attempt level even though the within-run re-queries
  were stable.
- **Candle fetch errors**: none (5m: {}, 1m_live: {}).

## Coverage (measured fills / total fills)

| Horizon | W1 | W2 | R1 | R2 |
|---|---|---|---|---|
| 60s | 0 / 237,455 (**0.0%**) | 288,747 / 427,765 (67.5%) | 68,273 / 79,259 (86.1%) | 220,474 / 220,474 (100%) |
| 300s | 111,376 / 237,455 (46.9%) | 427,765 / 427,765 (100%) | 79,259 / 79,259 (100%) | 220,474 / 220,474 (100%) |
| 600s | 111,376 / 237,455 (46.9%) | 427,765 / 427,765 (100%) | 79,259 / 79,259 (100%) | 220,474 / 220,474 (100%) |

- 60s W1 coverage is 0% **by construction**: the 1m archive starts
  Dec 5 03:27 UTC, inside W2. There is no 60s price grid for W1 at all.
- 300s/600s W1 coverage is 46.9% because the live 5m cache only
  serves from ~Nov 22; W1 fills before that have no 5m grid.
- 60s coverage is <100% in W2/R1 because the 60s grid covers only
  BTC/ETH/HYPE (archive) plus live-1m fallback coins; 8 wallets in W2
  trade only non-covered coins (60s n=0 despite fills).

## Persistence results (Spearman ρ, gate ρ > 0.3, n ≥ 8)

| Test | Horizon | ρ | n | Verdict |
|---|---|---|---|---|
| 10-day W1 vs W2 | 60s | — | 0 | **INCONCLUSIVE** (no W1 grid) |
| 10-day W1 vs W2 | 300s | +0.045 | 22 | FAIL |
| 10-day W1 vs W2 | 600s | +0.177 | 22 | FAIL |
| Replication R1 vs R2 | 60s | +0.191 | 16 | **FAIL** |
| Replication R1 vs R2 | 300s | **+0.503** | 16 | **PASS** |
| Replication R1 vs R2 | 600s | −0.047 | 16 | FAIL |

Gate (60s replication, ρ > 0.3, n ≥ 8, target n ≥ 30): **FAIL**.
The 10-day 60s gate is INCONCLUSIVE by construction.

## The replication question, answered

Batch 59's 60s pass (ρ +0.500, n=17, 36h windows, 55 wallets) does
**NOT** replicate at larger n:

- Replication split (R1/R2, ~2.2 days each, inside the archive span):
  ρ +0.191, n=16 — **below the 0.3 gate and below the n ≥ 30 target**.
  Only 16 wallets qualified (≥10 measured 60s fills in both halves);
  the short halves plus the timed-out wallets' missing W2 data cap n.
- The 16 qualifiers' 60s markouts (R1 → R2, bp): Apex +12.29 → −1.34,
  LB#9 +4.40 → −0.80, LB#47 +3.55 → −2.07, AIQuantPulse +3.01 →
  +0.23, Greg +1.94 → +0.29, GeorgV +1.35 → −1.88, LB#37 +0.35 →
  +0.38, LB#35 +0.06 → +1.34, Auros −0.77 → −0.13, LB#40 −1.17 →
  −1.93, NMTD −1.60 → +2.38, LB#36 −2.08 → −1.59, LB#29 −2.82 →
  −2.25, pakhom −6.98 → −10.11, Ultron −8.95 → +2.24, Queen −9.10 →
  −6.50. The R1 top (Apex +12.29) flips negative in R2; the R1
  bottom (Queen −9.10) stays negative. No stable ordering.
- The 10-day 60s test cannot even be run: W1 has no 60s grid.
- The only PASS in the whole unit is 300s on the replication split
  (ρ +0.503, n=16) — a 2.2-day-half result at a different horizon
  than the gate, on the same 16 wallets. It does not rescue the 60s
  thesis, and it did NOT hold on the 10-day windows (300s ρ +0.045).

## Per-wallet 60s markouts (W2, n ≥ 10; the ranking slow_copy_v4 uses)

Top: LB#44 +58.08 bp (n=257), V3 momentum +4.74 (24), Apex +4.05
(26), AIQuantPulse +1.63 (1,026), LB#35 +1.31 (21,791), LB#31 +1.30
(17,894), LB#23 +1.25 (9,785), LB#47 +1.19 (10,961).
Bottom: pakhom −9.03 (650), winning-fortunes −7.89 (79), Queen −7.83
(430), LB#3 −6.86 (12,676), songer1993.hl −4.70 (95).

Note the W2 60s top is dominated by small-n wallets (LB#44's +58.08
on 257 fills vs AIQuantPulse's +1.63 on 1,026). The v4 ranking gate
requires 600s > 0 in BOTH 10-day windows, which filters most of this
noise — see `strategies/slow_copy_v4/eligibility.py`.

Caveat on the 10-day n=22: the persistence qualifier is total fills
≥ 10 per window, not measured markout n ≥ 10. LB#26 qualifies with a
W1 300s markout measured on **1 fill** (−19.46 bp). One wallet's W1
rank is single-fill noise; removing it does not change the verdict
(ρ stays < 0.3), but the n=22 headline overstates the measured sample
by one.

## Verdict

**FAIL — the batch-59 60s pass does not replicate.** At n=16 on the
replication split, 60s persistence is ρ +0.191 (gate 0.3); on the
10-day windows it is unmeasurable (no W1 60s grid). 300s/600s 10-day
persistence is also a fail (ρ +0.045 / +0.177, n=22). The lone 300s
replication pass (ρ +0.503, n=16, 2.2-day halves) is a thin,
horizon-mismatched signal, not a replication of the 60s claim.

Implications for the ledger:

1. **Markout persistence is not robust.** Four of the last five
   persistence readings (batch 58: 10m +0.321 / 15m +0.086 / 60m
   −0.136; batch 59: 300s +0.118 / 600s −0.061; batch 60: 300s
   +0.045 / 600s +0.177 / 60s-repl +0.191) fail the 0.3 gate. The
   batch-59 60s +0.500 (n=17) looks like a small-n fluctuation, not
   a durable edge. The copy thesis stays on probation — and the
   markout leg of it is now the weakest link, not the strongest.
2. **The 60s question is unanswerable on 10-day windows until the
   archive ages.** A real 10-day 60s test needs the 1m archive to
   cover both windows — i.e. not before ~Dec 15, when the archive
   spans Dec 5 → Dec 15. The replication split is the only 60s test
   available before then, and it failed.
3. **slow_copy_v4's ranking gate** (600s > 0 in both 10-day windows)
   is the honest use of this unit: it takes the 600s ranking as a
   weak filter, not a proven edge, and the fills-first gating does
   the real work. If v4's book is net-negative, the copy thesis
   should be closed, not re-tested at another horizon.
4. **Transport lesson (durable)**: curl completes what urllib
   truncates in this environment. Any future live-fetch unit should
   use the curl transport from the start — the urllib path cost
   batch 60 two full degraded runs (attempt 1: 2,819 fills) before
   the switch. The per-wallet 120 s budget also worked as designed:
   11 bursty wallets were capped instead of eating the timebox.

## Reproducibility

- `python3 -m strategies.markout_v2.run_markout_v2
  --timebox-minutes 45 --top-leaderboard 80 --max-attempts 2`
  (log: `/tmp/markout_v2_run5.log`; degraded attempt-1 results
  preserved as `strategies/markout_v2/results_attempt1_degraded.json`).
- `results.json` holds the full per-wallet scores (W1/W2/R1/R2),
  Spearman dicts, coverage, re-queries, zero-fill suspects, and the
  transport/retention metadata.
- Tests: `python3 -m unittest discover -s strategies/markout_v2 -t .`
  — 33/33 green, offline, no network.
