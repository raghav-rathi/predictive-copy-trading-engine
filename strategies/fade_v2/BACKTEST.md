# fade_v2 — Backtest

**Run:** 2026-12-07, `python3 -m strategies.fade_v2.run_backtest
--cache-dir /tmp/fade_v2_cache` from the repo root. (First live run
used the batch-57 side-based fill signs and was INVALIDATED by the
sign discovery below; the run was repeated with dir-based signs,
then repeated again after the partial-close tracking fix — the
book economics were identical across the last two runs. The numbers
here are the final, corrected run.)
**Data:** live Hyperliquid `userFillsByTime` (time-paged, 30-day
chunks, ~0.35s between calls, per-wallet call budget 120),
**383,998 fills across 55 wallets**; local 1h candles
`data/candles/{BTC,ETH,HYPE}_1h.csv`, 6,424 / 6,424 / 6,422 bars,
2026-03-14 22:00 → 2026-12-07 13:00 UTC; paged 5m candles
BTC 5,009 / ETH 5,008 / HYPE 5,028 bars, 2026-11-20 03:05 →
2026-12-07 14:00 UTC; 1m candles 5,002 bars each, 2026-12-04 02:40
→ 2026-12-07 14:00 UTC.
**Screening window:** 2026-09-08 14:00 → 2026-12-07 14:00 UTC
(90 days). **Markout window:** 2026-11-20 03:05 → 2026-12-07
14:00 UTC (the 5m-available window — see below).
**Simulation window:** 2026-11-17 14:00 → 2026-12-07 14:00 UTC.
**Costs:** maker fee 0.015%/side on filled legs; 0.1% adverse
slippage cap on fill prices (see CALIBRATION.md).
**Sizing:** fixed $500 notional per faded trade (half size).

## Verdict: technical PASS — do not graduate on it

The faded book is net-positive after fees over ≥100 trades
(**1,943 trades, net +$2,727.13, PF 2.27, expectancy +$1.40/trade**),
so the gate as written passes. Read the next three paragraphs
before treating that as an edge:

1. **One wallet carries the book.** LB-0xaac091f5 contributes
   +$4,090.81 on 1,005 trades (PF 6.74, win 58.8%). The other two
   wallets with closed trades LOSE: LB-0xb885ed57 −$1,362.85 on 781
   trades (PF 0.05, win 17.3%) and LB-0x9bbf17b0 −$0.83 on 157
   trades (PF 0.39, win 11.5%). Remove aac091f5 and the book is
   −$1,363.68 on 938 trades. A 4-wallet book where one wallet is
   +$4,091 and the next is −$1,363 is a single-wallet result, not
   a fade-the-loser edge.
2. **The PASS is horizon-fragile.** At the 15min markout horizon
   the dual gate admits exactly ONE wallet — LB-0xb885ed57, the
   loser (−$1,362.85). The 10min gate's star, aac091f5 (−0.00609
   at 15min vs the −0.008106 threshold), does not pass at 15min.
   The worst-markout wallet in the universe (b885ed57, −0.03934)
   is the worst fade in the book (PF 0.05): within the eligible
   set, a worse 10min markout predicts a WORSE fade, the opposite
   of the experiment's premise.
3. **Most fade exposure never closes in-window.** The four
   eligible wallets end the 20-day window with 220 open fade lots
   ($110,000 notional) and −$1,363.84 unrealised; aac091f5 alone
   holds 202 open lots. The leaders' median holds are 251–917h
   (10–38 days) — longer than the sim window — so the closed-trade
   PnL is a small, possibly unrepresentative slice of the fade
   exposure. The book also has no cap on concurrent open lots per
   wallet (see Caveats).

## The sign discovery (why the first run was thrown away)

Batch 57's `parse_fill` signs fills from `side` ("A" = buy). That
is backwards. Replaying all 383,998 fetched fills against each
fill's exchange-reported `startPosition`:

| sign source | position reproduced |
|---|---|
| `side` ("A" = buy, batch 57) | 95 / 81,407 BTC/ETH/HYPE fills |
| `dir` ("Open Long"/"Close Short" = buy, etc.) | 81,355 / 81,407 (52 residuals are same-millisecond ordering ties) |

The joint distribution is total: side "A" pairs ONLY with
sell-side dirs ("Close Long" 155,586; "Open Short" 27,882; "Sell"
3,467) and side "B" ONLY with buy-side dirs ("Open Long" 168,786;
"Close Short" 26,608; "Buy" 1,472). In this endpoint side "A" is
the ASK side (the user sold) and "B" the BID side (the user
bought) — the opposite of the batch-57 assumption. Fills also carry
flip dirs ("Long > Short", "Short > Long": position change is the
full signed size) and directionless dirs ("Settlement" 5 fills,
"Spot Dust Conversion" 10 fills), which fall back to the corrected
side mapping.

Consequences, all verified in this run:

* Batch 57's markouts are **negated**: every markout in its
  screening table has the wrong sign. Its gate-A verdicts do not
  stand as computed (its FAIL verdict — no book — may still hold
  under correct signs; that needs a re-screen of the 15 vaults,
  not assumed here).
* The batch-57 book's open/close decomposition is inverted for
  maker fills: a leader "Close Long" (side "A") would be treated
  as an open, opening a fade lot instead of closing one. The
  fade_v2 book is therefore a copy-and-adapt with dir-based
  parsing (see `book.py`), with a regression test proving a
  side-"A" "Close Long" closes the fade lot.
* This run signs every fill from `dir` (`eligibility.parse_fill_dir`).
  Median holds and PnL are unaffected by the fix (PnL sums
  `closedPnl`/fees, which carry no sign; FIFO holds are invariant
  under a global sign flip); markouts and the book are corrected.

A second inherited bug was found while validating the book: the
batch-57 book set the tracked leader position to 0.0 after ANY
close, losing the remainder on partial closes (952 spurious
`position_mismatches` on aac091f5 alone in the first corrected
run). Fixed in the fade_v2 copy (`pos -= close_sz * sign(pos)`);
the per-fill re-anchor to `startPosition` had already kept the
fade economics right, so the book numbers are identical before
and after the fix — and `position_mismatches` is now 0 on all
four books.

## Screening table (90d PnL, 5m-window markouts)

Markout = notional-weighted signed markout at 10min (primary) /
15min from **5m candles** (price = open of the first 5m bar at or
after t + horizon; effective horizon 10–15min / 15–20min).
Bottom-decile thresholds: **10min −0.006666, 15min −0.008106**
(35/55 wallets scored). Net PnL = Σ closedPnl − Σ fees over all
fills in the 90-day window. Median hold = median FIFO round-trip
hold. Gate counts: **A alone (10min) 4, A alone (15min) 4,
B alone 36, BOTH 4 (15min: 1)**.

| wallet | src | fills | markout 10m | markout 15m | A | net PnL | B | median hold | floors | ELIG |
|---|---|---|---|---|---|---|---|---|---|---|
| Aaroh | vault | 1797 | +0.00022 | -0.00091 | fail | $8 | fail | 30.8h | PASS | no |
| GeorgV Copytrading | vault | 1334 | -0.00098 | -0.00184 | fail | $6,559 | fail | 5.3h | PASS | no |
| Queen [Bee] | vault | 6546 | +0.00007 | -0.00011 | fail | $1,516 | fail | 6.0h | PASS | no |
| Kairos Fi | vault | 10601 | unscored | unscored | fail | $5,458 | fail | 31.1h | PASS | no |
| AIQuantPulse | vault | 29317 | +0.00141 | +0.00058 | fail | $27,817 | fail | 84.0h | PASS | no |
| V3 momentum | vault | 2619 | -0.00037 | +0.00050 | fail | $-6,368 | PASS | 13.1h | PASS | no |
| songer1993.hl | vault | 8276 | +0.00011 | -0.00001 | fail | $4,727 | fail | 5.6h | PASS | no |
| winning-fortunes | vault | 2768 | -0.00309 | -0.00194 | fail | $-52,839 | PASS | 74.4h | PASS | no |
| Apex Strategy | vault | 1794 | -0.00180 | -0.00240 | fail | $-5,061 | PASS | 101.2h | PASS | no |
| pakhom | vault | 11222 | -0.00035 | -0.00070 | fail | $-16,573 | PASS | 35.3h | PASS | no |
| Aquila Chrysaetos | vault | 520 | unscored | unscored | fail | $15,363 | fail | 34.9h | PASS | no |
| Vapor Vault | vault | 386 | unscored | unscored | fail | $5,876 | fail | 17.8h | PASS | no |
| Black Ops | vault | 4618 | -0.00239 | -0.00305 | fail | $-574,744 | PASS | 61.0h | PASS | no |
| Ultron | vault | 1450 | -0.00108 | -0.00164 | fail | $-423,318 | PASS | 66.0h | PASS | no |
| 69 Jump Street | vault | 1288 | -0.00083 | +0.00146 | fail | $12,357 | fail | 29.1h | PASS | no |
| LB-0xcfe27294 | leaderboard | 6924 | unscored | unscored | fail | $398,261 | fail | 1094.0h | PASS | no |
| LB-0xb581d667 | leaderboard | 30387 | +0.00539 | +0.00481 | fail | $-3,972,193 | PASS | 481.3h | PASS | no |
| LB-0x0c5d0549 | leaderboard | 286 | unscored | unscored | fail | $-735,715 | PASS | none | fail | no |
| LB-0xa9b95f2a | leaderboard | 195 | unscored | unscored | fail | $-4 | PASS | none | fail | no |
| LB-0x9bbf17b0 | leaderboard | 872 | -0.00780 | -0.00510 | PASS | $-2,873,569 | PASS | 916.9h | PASS | YES |
| LB-0xaac091f5 | leaderboard | 3974 | -0.01357 | -0.00609 | PASS | $-3,948,619 | PASS | 502.5h | PASS | YES |
| LB-0x3ee505ba | leaderboard | 4436 | -0.00642 | -0.00945 | fail | $84,262 | fail | 1.6h | PASS | no |
| LB-0x610b8dd6 | leaderboard | 3392 | unscored | unscored | fail | $-6,172,600 | PASS | 746.1h | PASS | no |
| LB-0xb885ed57 | leaderboard | 4588 | -0.03934 | -0.04826 | PASS | $-3,439,198 | PASS | 251.4h | PASS | YES |
| LB-0xeee0d806 | leaderboard | 279 | -0.00173 | -0.00094 | fail | $9,975 | fail | 1.8h | PASS | no |
| LB-0xdb3a5657 | leaderboard | 6259 | -0.00112 | -0.00228 | fail | $-4,329,549 | PASS | 64.2h | PASS | no |
| LB-0x53f8f390 | leaderboard | 2351 | +0.00542 | +0.00759 | fail | $-592,488 | PASS | 891.3h | PASS | no |
| LB-0xfd6a5315 | leaderboard | 10741 | unscored | unscored | fail | $370,821 | fail | 162.7h | PASS | no |
| LB-0x95dd806f | leaderboard | 117 | +0.00964 | +0.01075 | fail | $-1,220 | PASS | 2.1h | PASS | no |
| LB-0x45f71794 | leaderboard | 12026 | unscored | unscored | fail | $-2,327,798 | PASS | 524.4h | PASS | no |
| LB-0x153c8444 | leaderboard | 5606 | unscored | unscored | fail | $-4,470,618 | PASS | 103.0h | PASS | no |
| LB-0x27b8de41 | leaderboard | 7259 | +0.00018 | +0.00137 | fail | $-3,521,863 | PASS | 225.8h | PASS | no |
| LB-0x96a79239 | leaderboard | 305 | -0.00434 | -0.01320 | fail | $-405,037 | PASS | none | fail | no |
| LB-0x36197aa5 | leaderboard | 461 | +0.00007 | +0.00044 | fail | $-5,236 | PASS | none | fail | no |
| wanyekest | leaderboard | 8909 | +0.00058 | +0.00319 | fail | $-1,014,352 | PASS | 126.8h | PASS | no |
| LB-0x95da8596 | leaderboard | 19289 | -0.00491 | -0.00370 | fail | $-1,370,929 | PASS | 84.4h | PASS | no |
| LB-0x2e2b6070 | leaderboard | 521 | unscored | unscored | fail | $-2,375,067 | PASS | none | fail | no |
| LB-0x7e23ead9 | leaderboard | 963 | unscored | unscored | fail | $-1,369,669 | PASS | 416.9h | PASS | no |
| LB-0xdbe0780a | leaderboard | 5563 | unscored | unscored | fail | $511,331 | fail | 703.2h | PASS | no |
| LB-0xd978850b | leaderboard | 13047 | unscored | unscored | fail | $-422,419 | PASS | none | fail | no |
| LB-0x73ce82fb | leaderboard | 6626 | +0.00535 | +0.00121 | fail | $270,023 | fail | 211.3h | PASS | no |
| LB-0x5e13d5ce | leaderboard | 3839 | +0.00259 | +0.00455 | fail | $-1,537,515 | PASS | 137.1h | PASS | no |
| LB-0x7178cc2d | leaderboard | 5824 | -0.00076 | +0.00087 | fail | $-2,273,015 | PASS | 50.8h | PASS | no |
| LB-0x53969485 | leaderboard | 27388 | -0.00584 | -0.01063 | fail | $86,206 | fail | 472.4h | PASS | no |
| LB-0xdd7a3723 | leaderboard | 27963 | unscored | unscored | fail | $-205,055 | PASS | 66.0h | PASS | no |
| LB-0x95838086 | leaderboard | 16036 | -0.00079 | -0.00313 | fail | $-185,893 | PASS | 185.5h | PASS | no |
| LB-0xc69ae428 | leaderboard | 26097 | +0.00128 | +0.00071 | fail | $-50,356 | PASS | 100.0h | PASS | no |
| LB-0x75dacaf3 | leaderboard | 4 | unscored | unscored | fail | $0 | fail | 7.5h | fail | no |
| LB-0xbadbb1de | leaderboard | 913 | -0.00683 | -0.00365 | PASS | $-108,684 | PASS | 1.0h | PASS | YES |
| LB-0xfdf891f2 | leaderboard | 8817 | unscored | unscored | fail | $-583,596 | PASS | 428.4h | PASS | no |
| LB-0x866d4903 | leaderboard | 6382 | -0.00124 | -0.00225 | fail | $935,911 | fail | 45.0h | PASS | no |
| LB-0x106b01c7 | leaderboard | 18288 | unscored | unscored | fail | $-523,907 | PASS | 150.4h | PASS | no |
| LB-0xbf046bea | leaderboard | 249 | -0.00261 | +0.00216 | fail | $-4,168,188 | PASS | none | fail | no |
| LB-0x2b61e63b | leaderboard | 485 | unscored | unscored | fail | $-203 | PASS | none | fail | no |
| LB-0xae551d73 | leaderboard | 1801 | unscored | unscored | fail | $212,736 | fail | 0.2h | fail | no |

## What the table says about the dual gate (corrected signs)

* **Gate A passers (4):** 9bbf17b0 (−0.00780), aac091f5 (−0.01357),
  b885ed57 (−0.03934), badbb1de (−0.00683) — all four are also
  net-PnL-negative, so the intersection is non-empty this time
  (batch 57 found none). Near misses on A: 3ee505ba (−0.00642)
  and 53969485 (−0.00584) are net-positive, so they would fail B
  anyway.
* **Gate B passers (36):** of the 24 scored ones, 16 are
  markout-negative and **8 are markout-positive — the overtrader
  trap, still present but no longer the dominant pattern**. The
  biggest trap wallet is LB-0xb581d667 (−$3,972,193 net, markout
  +0.00539); LB-0x53f8f390 (−$592,488, +0.00542) and
  LB-0x95dd806f (−$1,220, +0.00964, the most markout-positive
  wallet in the universe) are the others of note. The biggest
  losers overall are now markout-NEGATIVE: db3a5657 −$4,329,549
  (−0.00112), bf046bea −$4,168,188 (−0.00261), aac091f5 −$3,948,619
  (−0.01357), b885ed57 −$3,439,198 (−0.03934). Under correct signs
  most big losers are bad at entries AND bad overall; batch 57's
  headline (Black Ops/Ultron as the most markout-positive
  wallets) was an artefact of the inverted sign — corrected,
  Black Ops is −0.00239 and Ultron −0.00108.
* **No vault passes either gate.** Closest vault on A is
  winning-fortunes (−0.00309 vs the −0.006666 threshold); the
  vault losers (Black Ops −$574,744, Ultron −$423,318) fail A by
  a wide margin under correct signs. All four eligible wallets
  are leaderboard discoveries, none is a vault.
* **20/55 wallets unscored** — no BTC/ETH/HYPE fills with ≥10
  scored fills in the 5m window (altcoin-only flow, e.g.
  LB-0xcfe27294 with 6,924 fills and a 1,094h median hold, or
  inactive since October: Kairos Fi, Aquila Chrysaetos,
  Vapor Vault). 12 of the 36 gate-B passers are unscored and can
  never pass the dual gate as constructed.
* **Floors bind for 10 wallets**, all leaderboard: 9 with no
  closed round trip at all (median hold none — e.g. 0c5d0549,
  a9b95f2a, 96a79239, 2e2b6070, d978850b, bf046bea, 2b61e63b),
  75dacaf3 with only 4 fills, and ae551d73 with a 0.2h median
  hold (sub-1h churn — the floor doing its job).

## Markout validation (5m-derived vs 1m-derived)

Window 2026-12-04 02:40 → 2026-12-07 14:00 UTC (the only window
where 1m candles exist: BTC/ETH/HYPE 5,002 1m bars each).
Same fills, same horizons, two price sources:

**Spearman ρ (5m vs 1m rank): 0.92 at 10min, 0.95 at 15min, over
23 wallets.** The 5m-derived markouts VALIDATE — the opposite of
batch 57's 1h-bar-close proxy (ρ = −0.15 vs true 60s). Values agree
in sign and magnitude (e.g. b885ed57: 10min 1m −0.05962 vs 5m
−0.04606; aac091f5: 1m −0.01261 vs 5m −0.01766). One disagreement
of note: badbb1de at 10min reads +0.00076 from 1m but −0.00665
from 5m (n=82) — its gate-A pass rests on the 5m reading and is
not corroborated on the overlap window (the windows differ: the
gate uses Nov 20 → Dec 7, the validation Dec 4 → Dec 7).

| wallet | 10m 1m | 10m 5m | 15m 1m | 15m 5m | n |
|---|---|---|---|---|---|
| GeorgV Copytrading | +0.00036 | +0.00029 | -0.00121 | -0.00307 | 220 |
| Queen [Bee] | +0.00118 | +0.00101 | +0.00186 | +0.00093 | 146 |
| AIQuantPulse | +0.00199 | +0.00192 | +0.00134 | +0.00119 | 768 |
| V3 momentum | -0.00057 | +0.00045 | +0.00239 | +0.00097 | 24 |
| songer1993.hl | -0.00077 | -0.00123 | -0.00033 | -0.00073 | 248 |
| Apex Strategy | -0.00290 | -0.00292 | -0.00614 | -0.00483 | 24 |
| pakhom | -0.01189 | -0.00968 | -0.00469 | -0.00481 | 88 |
| Black Ops | -0.00270 | -0.00258 | -0.00198 | -0.00108 | 131 |
| Ultron | -0.00291 | -0.00141 | -0.00118 | -0.00142 | 131 |
| 69 Jump Street | -0.00683 | -0.00975 | -0.01269 | -0.01477 | 21 |
| LB-0xb581d667 | +0.00441 | +0.00678 | +0.00924 | +0.01085 | 171 |
| LB-0x9bbf17b0 | -0.00586 | -0.00780 | -0.00518 | -0.00510 | 319 |
| LB-0xaac091f5 | -0.01261 | -0.01766 | -0.00849 | -0.00789 | 1038 |
| LB-0x3ee505ba | -0.00487 | -0.00642 | -0.00834 | -0.00945 | 204 |
| LB-0xb885ed57 | -0.05962 | -0.04606 | -0.05014 | -0.05740 | 718 |
| LB-0xeee0d806 | -0.00039 | +0.00097 | +0.00127 | +0.00273 | 119 |
| LB-0xdb3a5657 | +0.00058 | +0.00093 | -0.00036 | +0.00050 | 424 |
| LB-0x53f8f390 | +0.00217 | +0.00867 | +0.01051 | +0.01462 | 77 |
| LB-0x95dd806f | +0.00098 | +0.00115 | -0.00123 | -0.00076 | 29 |
| LB-0x96a79239 | -0.00848 | -0.00434 | -0.00831 | -0.01320 | 272 |
| LB-0x5e13d5ce | +0.00480 | +0.00489 | +0.00675 | +0.00850 | 457 |
| LB-0xc69ae428 | +0.00119 | +0.00392 | +0.00494 | +0.00533 | 193 |
| LB-0xbadbb1de | +0.00076 | -0.00665 | -0.00037 | +0.00668 | 82 |

## Fade book

| | |
|---|---|
| Eligible wallets | 4 (LB-0x9bbf17b0, LB-0xaac091f5, LB-0xb885ed57, LB-0xbadbb1de) |
| Faded trades | 1,943 (gate needs ≥100) |
| Win rate / PF / expectancy | 38.3% / 2.27 / +$1.40 per trade |
| Gross / fees / net | +$2,774.02 / $46.89 / **+$2,727.13** |
| Missed entries | 158 / 693 attempted (22.8%) |
| Skipped exits (leader closed a pre-window / missed position) | 740 |
| Open lots at window end | 220 ($110,000 notional, unrealised −$1,363.84) |
| Position mismatches | 0 (after the partial-close fix) |

Per wallet:

| wallet | trades | win | PF | gross | fees | net | missed | skipped exits | open lots (unreal.) |
|---|---|---|---|---|---|---|---|---|---|
| LB-0xaac091f5 | 1,005 | 58.8% | 6.74 | +$4,118.84 | $28.03 | **+$4,090.81** | 126/519 | 138 | 202 (−$1,980.49) |
| LB-0xb885ed57 | 781 | 17.3% | 0.05 | −$1,344.95 | $17.90 | **−$1,362.85** | 32/150 | 54 | 0 ($0.00) |
| LB-0x9bbf17b0 | 157 | 11.5% | 0.39 | +$0.13 | $0.96 | **−$0.83** | 0/24 | 144 | 18 (+$616.65) |
| LB-0xbadbb1de | 0 | — | — | $0.00 | $0.00 | **$0.00** | 0/0 | 404 | 0 ($0.00) |

Notes on the per-wallet books:

* **aac091f5** (sim fills: BTC 394, HYPE 1,079, spot @107/@142 208
  skipped) is the whole book: 1,005 closed faded trades, PF 6.74.
  It also ends with 202 open fade lots (−$1,980.49 unrealised) —
  the leader keeps opening faster than it closes, and the book
  mirrors every open with a fresh $500 lot, no cap.
* **b885ed57** (HYPE 814, BTC 54, xyz:ANT 363 skipped) is the
  counter-evidence: the worst 10min markout in the universe
  (−0.03934) produces the worst fade (PF 0.05, 17.3% win). Its
  entries look terrible at 10min and yet fading them loses on
  83% of round trips — either its exits are excellent, or the
  10min markout measures something the round-trip fade does not
  capture. Either way, gate A does not discriminate fade
  outcomes within the eligible set.
* **9bbf17b0** (BTC only, 319 fills) is breakeven on 157 trades
  (gross +$0.13, fees $0.96) with 144 skipped exits — most of the
  leader's closes are of pre-window positions the fade never
  opened.
* **badbb1de** (ETH 52, HYPE 352) produced no faded trade at all:
  all 404 sim-window fills are closes of pre-window positions
  (404 skipped exits, 0 entries attempted). The wallet went quiet
  on opens in the sim window (median hold 1.0h, 913 fills in 90
  days, but no opens Nov 17 → Dec 7).

## Data completeness

* Time-paged fetch recovered the full window for 54/55 wallets:
  cross-check vs plain `userFills` (most recent 2,000): **0
  missing fills for 54 wallets**. All 55 wallets were attempted
  and usable inside the 25-minute fetch timebox; no wallet hit
  the 120-call budget.
* **LB-0x73ce82fb: 642 missing fills** — all LINK, all inside a
  single 52-second burst on 2026-11-02 04:33 UTC (>2,000 fills
  in one hour: the paged chunk hit the cap and was recorded
  truncated). Its 90-day PnL (+$270,023) is therefore partial;
  it fails gate B by a wide margin, so eligibility is unaffected.
* **4 wallets truncated** (a chunk returned exactly 2,000 fills
  with span ≤ 1h): LB-0xb581d667, LB-0x73ce82fb, LB-0x53969485,
  LB-0xdd7a3723. Their 90-day PnLs are partial (the missing fills
  are outside the plain-`userFills` 2,000 window, so the missing
  count is unknown for the other three). None of the four is
  eligible (b581d667 fails A; 53969485 fails B; dd7a3723 is
  unscored; 73ce82fb fails B), so no eligibility verdict depends
  on a truncated wallet.
* Activity notes: Kairos Fi last fill 2026-10-24, Vapor Vault
  last fill 2026-10-21 (both inactive since — genuine, confirmed
  by the cross-check, not a fetch gap); LB-0x75dacaf3 has 4 fills
  in 90 days. Wallets go quiet for days at a time, consistent
  with episodic vault activity.
* Markout coverage: 35/55 wallets scored (min 21 scored fills,
  69 Jump Street); the 5m window (Nov 20 → Dec 7) is short, so
  wallets inactive in that window are unscored even with thousands
  of 90-day fills.

## Caveats (do not skip)

1. **Sign fix changes batch-57 history.** Batch 57's markouts are
   negated and its gate-A verdicts do not stand as computed. Any
   ledger record that cites batch-57 markouts (fade_loser_book,
   markout_scorer) needs a re-screen with dir-based signs before
   it is trusted. This unit's numbers are the corrected ones.
2. **Markout window ≠ PnL window.** Gate (a) uses Nov 20 → Dec 7
   (17.6 days, the 5m-available window); gate (b) uses Sep 8 →
   Dec 7 (90 days). A wallet's 10min markout is a ~2.5-week
   measurement, its PnL a 90-day one. The 5m history cap forces
   this; a 1m/5m candle archive (or live collection) is the fix.
3. **In-sample screening.** The 90-day screening window overlaps
   the 20-day simulation window (Nov 17 → Dec 7). A cleaner design
   screens on Sep 8 → Nov 17 and trades Nov 17 → Dec 7. The
   overlap inflates the book's apparent edge (the eligible wallets
   were picked partly on sim-window behaviour).
4. **One-wallet book + horizon fragility.** See Verdict: the PASS
   is aac091f5 alone, and the 15min gate admits only the loser.
   Do not graduate fade_v2 to forward paper on this print.
5. **No cap on concurrent open lots.** The book opens a fresh
   $500 fade lot per leader open with no per-wallet exposure cap:
   aac091f5 ends with 202 open lots ($101,000 notional). A cap
   (e.g. max 10 open lots / $5,000 per wallet) is the obvious
   next change — it also bounds the unrealised overhang that the
   closed-trade gate ignores.
6. **Sim window shorter than leader holds.** Eligible leaders hold
   251–917h median; the 20-day window closes only a fraction of
   the fade lots opened. Closed-trade PnL is a partial view; the
   open-lot mark-to-market (−$1,363.84 combined) is memo only.
7. **Net PnL is realised-only.** Σ closedPnl − Σ fees excludes
   unrealised PnL on positions still open at Dec 7 14:00 UTC.
8. **Leaderboard discovery is not a ranking.** The 40 leaderboard
   wallets were picked by worst 30-day PnL for discovery only;
   leaderboard PnL is not perp-only and rewards leverage/luck.
   The dual gate (fills-based) does the selecting, never the
   leaderboard number.
