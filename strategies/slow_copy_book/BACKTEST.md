# Slow-copy paper book — Backtest

**Run:** 2026-12-06 ~14:20 UTC, `python3 strategies/slow_copy_book/run_backtest.py`
**Windows:** W1 2026-11-16 14:00 → 2026-11-26 14:00 UTC;
W2 2026-11-26 14:00 → 2026-12-06 14:00 UTC (ms
`[1794837600000, 1795701600000, 1796565600000)`, verified with
`date -d`).
**Fetch:** 380 s (6.3 min, inside the 25-min timebox). 15 wallets,
0 fetch failures, 0 candle failures. 57 coins' 1m candles fetched.
Local 1h cache: BTC/ETH 6,400 bars, HYPE 6,398 bars, through
2026-12-06 13:00 UTC.
**Tests:** 37 unit tests, all green (offline, mocked HTTP).

## Gate verdict: INCONCLUSIVE

Only **78 copied trades** (< 100 required) from a single eligible
wallet. The gap-share test is also undefined because the median
leader edge per trade is **negative** (−$5.91). Book net +$452.37
is entirely unrealized mark-to-market (see below); realized book
net is **−$182.96**.

## Finding 0 — 1m candles only go back ~3.5 days (read first)

`candleSnapshot` 1m returns **at most the most recent 5,000
candles** (~3.47 days). Verified after the run: requesting 6,000
minutes of 1m candles returned exactly 5,000, starting at
now−5,000 min; 1m windows ending 5 days ago return `[]`, while
1h candles for Nov 16–17 return normally. At run time the 1m
coverage began ~**2026-12-03 03:00 UTC**.

Consequences:

- Every markout in this run is a **Dec 3–6 estimate**, not a
  20-day measure. Coverage (fraction of fill notional with a
  markout) is 22–89% per wallet; the <50% coverage gate fired for
  8 wallets.
- The coverage gate **changed no verdict**: every wallet that
  failed coverage also failed on markout sign, and both wallets
  that passed the markout signs (AIQuantPulse 89%, 69 Jump Street
  67%) cleared 50% coverage. The 1/15 eligibility outcome is
  therefore not an artifact of the coverage gate — but the
  markout *values* are late-window estimates and must be quoted
  as such.
- The sibling `markout_scorer` experiment (same batch) has the
  same exposure, worse: its window constants land on
  2026-10-24 → 2026-11-13, where no 1m candles exist at all, so
  its markouts would be entirely unmeasurable. Flagged to the
  coordinator; not this strategy's dir to fix.

## Eligibility table (full 20-day window for fills/DD/hold/count)

| Wallet | Fills | Closes | 60s bp | 10min bp | Cov | MaxDD% | MedHold | Top coin | Eligible |
|---|---|---|---|---|---|---|---|---|---|
| Aaroh | 147 | 54 | −22.3 | −7.3 | 32% | 1607.0% | 8.11h | ETH 57% | no |
| GeorgV Copytrading | 500 | 210 | −13.5 | +9.5 | 58% | 19.0% | 0.76h | BTC 63% | no |
| Queen [Bee] | 1850 | 809 | −0.6 | +8.6 | 41% | 221.7% | 3.88h | XMR 19% | no |
| Kairos Fi | 0 | 0 | — | — | 0% | — | — | — | no |
| AIQuantPulse | 2000 | 781 | +3.1 | +20.3 | 89% | 600.3% | 10.71h | BTC 41% | no |
| V3 momentum | 395 | 128 | −22.5 | −49.4 | 22% | 625.3% | 5.17h | ZEC 36% | no |
| songer1993.hl | 2000 | 977 | −4.7 | −4.4 | 62% | 110.1% | 0.80h | BTC 93% | no |
| winning-fortunes | 268 | 112 | −92.4 | −122.5 | 23% | 3793.4% | 23.61h | HYPE 48% | no |
| Apex Strategy | 389 | 206 | +17.7 | −20.4 | 38% | 5316.7% | 26.75h | BTC 18% | no |
| pakhom | 1999 | 761 | −12.6 | −62.4 | 26% | 4377.2% | 51.07h | HYPE 51% | no |
| Aquila Chrysaetos | 19 | 0 | +9.0 | −8.8 | 100% | — | — | BTC 56% | no |
| Vapor Vault | 0 | 0 | — | — | 0% | — | — | — | no |
| Black Ops | 223 | 89 | −3.8 | −30.7 | 30% | — | 77.00h | BTC 100% | no |
| Ultron | 95 | 31 | −0.4 | −33.8 | 22% | — | 13.00h | BTC 100% | no |
| **69 Jump Street** | 173 | 88 | **+1.8** | **+4.2** | 67% | **0.0%** | **15.28h** | BTC 67% | **YES** |

**Eligible: 1/15.**

Fail reasons per wallet (gates: markouts > 0, DD < 30%,
hold >= 4h, >= 50 fills, top coin <= 80%, coverage >= 50%):

- Aaroh: coverage 32%, both markouts negative, DD 1607%.
- GeorgV: 60s markout −13.5bp, median hold 0.76h (fast trader).
  DD 19.0% passes — the only wallet with a sane DD against a
  large peak (cum net PnL +$11,836.62).
- Queen [Bee]: coverage 41%, 60s −0.6bp, DD 221.7%, hold 3.88h
  (just under 4h — nearest miss on hold).
- Kairos Fi: 0 fills in window — **inactive**: most recent fill
  2026-10-24 (verified by re-fetch).
- AIQuantPulse: **passes both markouts (+3.1/+20.3bp) and hold
  (10.71h)** — fails only on DD 600.3%. Nearest miss overall.
  Cum net PnL +$14,329.78.
- V3 momentum: coverage 22%, both markouts negative, DD 625.3%.
- songer1993.hl: both markouts negative, DD 110.1%, hold 0.80h,
  BTC 93% of volume.
- winning-fortunes: coverage 23%, markouts −92.4/−122.5bp (worst
  in the run), DD 3793.4%.
- Apex Strategy: 60s +17.7bp but 10min −20.4bp, DD 5316.7%.
- pakhom: coverage 26%, both markouts negative, DD 4377.2%.
- Aquila Chrysaetos: 19 fills, 0 closes (all opens, no round
  trips), 10min −8.8bp, DD undefined.
- Vapor Vault: 0 fills in window — **inactive**: most recent fill
  2026-10-21 (verified by re-fetch).
- Black Ops: coverage 30%, both markouts negative, cum net PnL
  −$219,832.43 (never a positive peak — DD undefined),
  BTC 100% of volume.
- Ultron: coverage 22%, both markouts negative, cum net PnL
  −$116,775.92 (DD undefined), BTC 100% of volume.
- 69 Jump Street: passes everything. Cum net PnL +$1,583.52,
  DD 0.0% (cumulative PnL never declined over its 88 closes).

Notes on the numbers:

- **DD% definition sensitivity:** max DD is measured against the
  peak *cumulative PnL*, so a wallet whose peak cum PnL was small
  (tens of dollars) shows a huge percentage from a modest dollar
  loss (e.g. Apex 5316.7% on cum −$5,485.43). Only GeorgV's 19.0%
  is measured against a large peak. The DD gate as specified is
  still applied as written; a dollar-based DD would be a better
  gate and is noted for a future revision — not changed here.
- **2000-fill cap truncation:** 13/15 wallets hit the cap.
  Effective lookbacks: GeorgV full 20 days (earliest fill
  Nov 16 14:00 UTC); Aaroh/Queen/V3/winning-fortunes/Apex from
  Nov 16 ~14:30–15:30; songer from Nov 19; Black Ops/Ultron from
  Nov 20; pakhom from Nov 22; AIQuantPulse and 69 Jump Street
  only **Dec 1–6** (earliest fills Dec 1 12:40 and 09:05 UTC).
  The single eligible wallet is screened on 5 days, not 20.
- **Markout signs:** of the 13 wallets with measurable markouts,
  9 have a negative 60s markout and 9 a negative 10min markout,
  even on the late-window subset (the other two had no fills in
  the window at all). The leader universe is not markout-positive
  in this window — consistent with the crash regime (see below).

## Copy book — 69 Jump Street only

- Round trips: 168 total; **78 in-scope (all BTC)**, 90
  out-of-scope (other coins, no local 1h candles — excluded,
  not missed). All 78 fall in W2 (wallet's fills start Dec 1).
- W1: 0 trades. W2 = combined (below).

| | W1 | W2 / combined |
|---|---|---|
| Copied trades | 0 | 78 |
| Filled (both legs) | 0 | 5 |
| Entry-missed | 0 | 53 |
| Exit-missed | 0 | 20 |
| Median gap | — | −$30.09 |
| Median leader edge / trade | — | −$5.91 |
| Median gap share | — | undefined (median edge ≤ 0) |
| Total leader edge | $0.00 | −$73.30 |
| Total follower net | $0.00 | +$452.37 |
| Fees | $0.00 | $4.50 |
| **Book net** | **$0.00** | **+$452.37** |

Decomposition of the +$452.37 (important — it is not realized
profit):

- 5 filled trades: follower net **−$182.96**. All five are lots
  of one long, BTC ~$61,018 → ~$58,804 (leader edge ≈ −$36.3
  each). Gap **$0.30 each** — exactly the 2-leg maker fee: when
  both legs fill, the follower replicates the leader exactly.
- 53 entry-missed trades: follower net $0.00, leader edge
  +$78.52 forgone (follower saved by not taking them — their
  edge was positive on balance).
- 20 exit-missed trades: follower net **+$635.28** (leader edge
  +$29.59). These are longs entered ~$44.6k whose exits missed;
  they are **marked at the window-end close ($46,065)** and are
  still open at window end. The +$635.28 is unrealized MTM from
  the post-exit bounce, not realized profit.

Realized book net (filled trades only): **−$182.96**.
MTM on open positions: +$635.28. Reported book net +$452.37 is
the sum.

**Fill rate 6.4% (5/78). All 73 misses are `slippage-cap`,
zero are `no-touch`.** In the Nov 30–Dec 6 crash (BTC ~$61k →
~$46k), the next hourly bar's open was routinely > 0.1% away
from the leader's fill price on both sides (27 short entries,
26 long entries missed; all 20 exit misses are long exits).
This is the ledger's "slippage caps cancelling runaway winners"
in its pure form — but here the cap cancels nearly *everything*,
entries and exits alike, because a 1h bar in a crash moves far
more than 0.1% from the leader's fill. The ALO model as
specified (0.1% cap, next-1h-bar granularity) is effectively
unfillable in this regime.

## Verdict

**INCONCLUSIVE** — 78 < 100 copied trades, and the median
leader edge is negative so the gap-share gate is undefined.
What the run does establish:

1. The eligibility screen is strict and mostly binds on
   markouts: only 2/15 wallets are markout-positive on both
   horizons in the measurable (Dec 3–6) window, and only one
   of those survives the DD gate.
2. The follower gap is *not* the binding problem when fills
   happen: gap = fees only ($0.30/trade). The binding problem
   is *getting filled at all* in a fast market — 93.6% of
   legs missed on the slippage cap.
3. The eligible leader's median round trip lost money
   (−$5.91/trade on $1,000 notional) in W2: even perfect
   copying of this wallet's median trade loses. Its edge, if
   any, is in the tails, not the median.
4. The +$452.37 book net must not be quoted as profit: it is
   unrealized MTM on 20 open longs. Realized: −$182.96.

## Reproducibility

- `backtest_results.json` in this directory holds the full
  eligibility table, per-trade ledger (78 trades), and gate
  verdict from this run.
- Live 1m-candle coverage is time-sensitive: re-running later
  shifts the 5,000-candle window forward, so markout coverage
  for Dec 3–6 fills will decay as the window moves. The numbers
  above are pinned to the 2026-12-06 ~14:20 UTC run.
