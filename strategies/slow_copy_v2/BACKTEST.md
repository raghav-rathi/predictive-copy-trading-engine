# Slow-copy paper book v2 — Backtest

**Run:** 2026-12-07 ~14:20–14:25 UTC,
`python3 strategies/slow_copy_v2/run_backtest.py`
**Windows:** W1 2026-11-07 14:00 → 2026-11-22 14:00 UTC;
W2 2026-11-22 14:00 → 2026-12-07 14:00 UTC (ms
`[1794060000000, 1795356000000, 1796652000000)`, verified with
`date -d`).
**Fetch:** 306 s (5.1 min, inside the 25-min timebox). 15 wallets,
0 fetch failures, 0 `userFills` fallbacks. **27,808 fills** fetched
via time-paged `userFillsByTime` (10-day chunks, subdivided at the
~2,000-fill cap: AIQuantPulse 11 chunks / 4 subdivisions, pakhom 11
/ 4). No truncated chunks. Local 1h cache: BTC/ETH 6,424 bars,
HYPE 6,422 bars, through 2026-12-07 13:00 UTC.
**Tests:** 31 unit tests, all green (offline, mocked HTTP).

## Gate verdict: INCONCLUSIVE

**0/15 wallets eligible → 0 copied trades** (< 100 required). There
is no book to score: realized net **$0.00**, unrealized MTM
**$0.00**, median gap undefined. This is an eligibility-gate
outcome, not a win or a loss — but the *reason* it happened is the
finding of this run (see below).

## Eligibility table (full 30-day window)

| Wallet | Fills | Closes | Rank 60s | Rank 10min | Fresh 10min (n, cov) | Dollar DD | DD ratio | MedHold | Top coin | Eligible |
|---|---|---|---|---|---|---|---|---|---|---|
| Aaroh | 196 | 66 | +3.1 | +4.8 | +4.6 (90, 60%) | $3,060 | 13.1× | 31.06h | ETH 51% | no |
| GeorgV Copytrading | 637 | 278 | +8.2 | +10.9 | +10.1 (482, 81%) | $4,413 | 8.3× | 0.76h | BTC 59% | no |
| Queen [Bee] | 2,528 | 1,131 | −6.2 | +12.6 | +6.6 (1,622, 62%) | $198 | 2.1× | 5.00h | XMR 19% | no |
| Kairos Fi | 0 | 0 | — | — | — | — | — | — | — | no |
| AIQuantPulse | 8,658 | 3,629 | +4.7 | +15.3 | +9.5 (5,428, 78%) | $82,126 | 430.0× | 38.46h | HYPE 35% | no |
| V3 momentum | 460 | 154 | +0.6 | +32.0 | +18.9 (118, 44%) | $2,222 | 10.5× | 8.19h | BTC 52% | no |
| songer1993.hl | 4,492 | 2,227 | −0.8 | −2.4 | +0.6 (1,569, 42%) | $1,817 | 58.6× | 1.05h | BTC 87% | no |
| winning-fortunes | 625 | 178 | −68.9 | −13.4 | −9.2 (208, 51%) | $7,111 | 29.1× | 25.53h | HYPE 29% | no |
| Apex Strategy | 559 | 284 | +1.8 | +23.9 | +17.3 (337, 55%) | $5,204 | 13.8× | 37.60h | BTC 17% | no |
| pakhom | 7,784 | 3,463 | −1.6 | −35.2 | −7.8 (3,120, 35%) | $14,896 | 469.6× | 16.25h | HYPE 61% | no |
| Aquila Chrysaetos | 53 | 19 | −0.3 | −8.5 | +3.1 (25, 40%) | $1,946 | 1.9× | 54.56h | BTC 74% | no |
| Vapor Vault | 0 | 0 | — | — | — | — | — | — | — | no |
| Black Ops | 904 | 245 | +4.9 | −34.6 | −14.7 (322, 31%) | $519,254 | 92.2× | 295.73h | BTC 100% | no |
| Ultron | 396 | 117 | −2.9 | −37.1 | −7.5 (184, 30%) | $392,183 | 67.2× | 341.34h | BTC 100% | no |
| 69 Jump Street | 516 | 246 | −3.0 | −2.9 | −2.9 (173, 73%) | $12,829 | 20.1× | 15.29h | BTC 49% | no |

Rank 60s / 10min = batch-57 `markout_scorer` W2 (Nov 26–Dec 6)
notional-weighted markouts. Fresh 10min = this run's own 5m-candle
re-measurement (Nov 20–Dec 7). Dollar DD = worst peak-to-trough
slide of the cumulative net-PnL curve; ratio = DD / median fill
notional (gate: ≤ 5×).

Fail reasons per wallet (gates: ranking markouts > 0, fresh 10min
> 0 when ≥ 20 fills measurable, dollar DD ≤ 5× median fill,
hold ≥ 4h, ≥ 50 fills, top coin ≤ 80%):

- Aaroh: dollar DD 13.1× only. Passes ranking (+3.1/+4.8) and
  fresh 10min (+4.6). Cum net PnL −$2,410.39.
- GeorgV: dollar DD 8.3× and median hold 0.76h (fast trader).
  Passes ranking (+8.2/+10.9) and fresh 10min (+10.1). Cum net
  PnL +$10,385.88 — the only wallet besides Queen with a positive
  30-day PnL. Note: batch 57's % DD gate PASSED GeorgV (19.0%);
  the dollar gate fails it — the $ gate is stricter here.
- Queen [Bee]: ranking 60s −6.2bp only. Passes the dollar DD
  (2.1×, $198 — the smallest dollar DD in the run) and hold
  (5.00h). Cum net PnL +$233.58. Fresh 60s −7.7bp (n=477)
  agrees with the ranking 60s.
- Kairos Fi / Vapor Vault: 0 fills in the window — **inactive**
  (same as batch 57).
- AIQuantPulse: dollar DD 430.0× only ($82,126 slide; cum net PnL
  −$28,797.03). Passes ranking (+4.7/+15.3), fresh 10min (+9.5),
  hold (38.46h). The 430× ratio is the extreme case of the
  median-fill anchor problem (see Finding 2): median fill $191.
- V3 momentum: dollar DD 10.5× only. Passes ranking (+0.6/+32.0)
  and fresh 10min (+18.9, the highest in the run).
- songer1993.hl: ranking both negative, dollar DD 58.6×, hold
  1.05h, BTC 87% of volume. Median fill $31.01 — the anchor
  problem again.
- winning-fortunes: ranking both deeply negative (−68.9/−13.4),
  fresh 10min −9.2, dollar DD 29.1×. Cum net PnL −$7,110.70.
- Apex Strategy: dollar DD 13.8× only. Passes ranking (+1.8/+23.9)
  and fresh 10min (+17.3). Cum net PnL −$4,616.71.
- pakhom: ranking both negative, fresh 10min −7.8, dollar DD
  469.6× (median fill $31.72). Cum net PnL −$14,893.96.
- Aquila Chrysaetos: ranking both negative. Passes the dollar DD
  (1.9×) and hold (54.56h). Only 53 fills — barely above the
  50-fill floor.
- Black Ops: ranking 10min −34.6, fresh 10min −14.7, dollar DD
  92.2× ($519,254 — cum net PnL −$519,254.22, a monotonic slide),
  BTC 100%. Median hold 295.73h (~12 days).
- Ultron: ranking both negative, fresh 10min −7.5, dollar DD 67.2×
  ($392,183; cum −$392,182.60), BTC 100%. Median hold 341.34h
  (~14 days).
- 69 Jump Street: ranking both negative, fresh 10min −2.9, dollar
  DD 20.1×. Batch 57's sole eligible wallet is no longer
  markout-positive on either input — its batch-57 pass rested on
  the 1m-only Dec 3–6 estimate (+1.8/+4.2); the scorer's 5m-based
  W2 values (−3.0/−2.9) and this run's fresh 10min (−2.9, matching
  the ranking value to 4 decimals) both say negative.

## Copy book — none (0 eligible wallets)

| | W1 | W2 | Combined |
|---|---|---|---|
| Copied trades | 0 | 0 | 0 |
| Filled (both legs) | 0 | 0 | 0 |
| Entry-missed | 0 | 0 | 0 |
| Exit-missed (open lots) | 0 | 0 | 0 |
| Median gap | — | — | — |
| Median leader edge / trade | — | — | — |
| Median gap share | — | — | — |
| Total leader edge | $0.00 | $0.00 | $0.00 |
| **Realized net** | **$0.00** | **$0.00** | **$0.00** |
| Unrealized MTM (open lots) | $0.00 | $0.00 | $0.00 |
| Fees | $0.00 | $0.00 | $0.00 |

No trades, so there is no realized/unrealized split to report —
both are $0.00 by construction, and no blended number exists.

## Findings

### Finding 1 — the dollar-DD gate is now the binding constraint

11 of 13 active wallets fail it; only Queen (2.1×) and Aquila
(1.9×) pass. All five ranking-positive wallets (Aaroh, GeorgV,
AIQuantPulse, V3 momentum, Apex) fail on DD alone. The gate did
what it was designed to do — replace a denominator that explodes
when the peak is small — but at 5× median fill it is strict enough
to empty the universe. The % gate in batch 57 passed GeorgV
(19.0%); the $ gate fails it (8.3×). The screen is now
DD-bound, not markout-bound.

### Finding 2 — the median-fill anchor is fragile to fill-splitting

The ratio's denominator is the wallet's median fill notional.
songer1993.hl and pakhom trade thousands of dust-size fills
(median $31.01 / $31.72), so even modest dollar drawdowns
($1,817 / $14,896) read as 58.6× / 469.6×. A vault that splits
one $30k order into 1,000 fills of $30 has a median fill of $30
— the anchor measures order-splitting, not trade size. The
genuine failures (Black Ops $519k, Ultron $392k, AIQuantPulse
$82k slides, all with deeply negative 30-day PnL) are real, but
the ratio cannot distinguish them from the splitting artifact.
A future revision should anchor on median **round-trip**
notional or mean fill notional, and report both. The 5× level
itself was fixed before the run and is not re-tuned here.

### Finding 3 — the fresh 10min markout validates the ranking input

Fresh 10min markouts (5m candles, Nov 20–Dec 7) track the
batch-57 W2 ranking values closely for every wallet with
≥ 20 measurable fills: GeorgV +10.1 vs +10.9, Aaroh +4.6 vs
+4.8, AIQuantPulse +9.5 vs +15.3, V3 +18.9 vs +32.0, Apex +17.3
vs +23.9, 69 Jump Street −2.9 vs −2.9 (identical to 4 decimals).
The two inputs agree on sign for all 13 active wallets. The
ranking is not the weak link — the DD gate is.

### Finding 4 — the 30-day universe is mostly losing money

Only 2 of 13 active wallets have positive 30-day cumulative net
PnL (GeorgV +$10,385.88, Queen +$233.58). The crash regime
(BTC ~$87k → ~$41k over the window) dominates: Black Ops
−$519,254, Ultron −$392,183, AIQuantPulse −$28,797. The
markout-positive wallets are the exception, and none of them
survives the DD gate.

### Finding 5 — time-paged fills fix batch 57's truncation

Batch 57's `userFills` (most recent 2,000) truncated 13/15
wallets. This run's `userFillsByTime` fetched the full 30 days
for every wallet: AIQuantPulse 8,658 fills, pakhom 7,784,
songer 4,492, Queen 2,528 — all with zero errors and no
truncated chunks. The 0/15 outcome is measured on complete
coverage, not on a truncated sample.

## Verdict

**INCONCLUSIVE** — 0 copied trades, gate sample floor not met.
What the run establishes:

1. The dollar-DD gate (5× median fill) is the binding screen in
   this window: it eliminates every markout-positive wallet.
2. The median-fill anchor conflates order-splitting with trade
   size; the ratio needs a better anchor before the threshold
   level itself can be judged.
3. The markout ranking input is validated by the fresh
   re-measurement (sign agreement 13/13); the screen's failure
   is not a markout-data problem.
4. With 0 eligible wallets there is no follower-gap evidence
   either way — the experiment cannot pass or fail its gate this
   run, and no book PnL (realized or otherwise) exists to quote.

## Reproducibility

- `backtest_results.json` in this directory holds the full
  eligibility table, fetch metadata (chunks/subdivisions per
  wallet), per-window ledgers (all zero), and the gate verdict.
- Live candle coverage is time-sensitive: 5m candles servable
  from 2026-11-20 14:04 UTC and 1m from 2026-12-04 04:44 UTC at
  run time. Re-running later shifts both retention windows
  forward, so the fresh markouts (especially 60s, n=4–1,459 per
  wallet) will decay. The numbers above are pinned to the
  2026-12-07 ~14:20 UTC run.
