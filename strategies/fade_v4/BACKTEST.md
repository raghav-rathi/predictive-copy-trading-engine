# fade_v4 — Backtest

**Run:** 2026-12-09, `python3 -m strategies.fade_v4.run_backtest
--cache-dir /tmp/fade_v4_cache` from the repo root (two attempts:
the first full run completed screening, sim fetch and validation
but crashed on the fade book — an eligible wallet whose sim
fetch had expired its timebox had no fills, and the shared engine
raises KeyError for a wallet it never sees; fixed by excluding
such wallets explicitly and raising the sim-fetch timebox to
20 min — see CALIBRATION.md; the rerun reused the cache and
completed, EXIT=0).
**Data:** live Hyperliquid `userFillsByTime` (time-paged, 30-day
chunks, 0.5s between calls, per-wallet call budget 120, curl
transport with retries — see CALIBRATION.md "Transport"),
**545,099 fills across 95 wallets** in the screen window +
sim-window fills for the 24 gate-B passers; local 1h candles
`data/candles/{BTC,ETH,HYPE}_1h.csv`, 6,472 / 6,472 / 6,470 bars,
2026-03-14 22:00 → 2026-12-09 13:00 UTC; paged 15m candles
BTC 5,006 / ETH 5,005 / HYPE 5,012 bars, 2026-10-18 09:15 →
2026-12-09 14:00 UTC; 5m candles BTC 5,016 / ETH 5,015 /
HYPE 4,988 bars, 2026-11-22 04:05 → 2026-12-09 14:00 UTC
(validation only).
**Screening window:** 2026-08-20 14:00 → 2026-11-18 14:00 UTC
(90 days). **Markout window:** 2026-10-18 09:15 → 2026-11-18
14:00 UTC (the 15m-available window — see below).
**Simulation window:** 2026-11-18 14:00 → 2026-12-09 14:00 UTC
(21 days).
**Costs:** maker fee 0.015%/side on filled legs; 0.1% adverse
slippage cap on fill prices (see CALIBRATION.md).
**Sizing:** fixed $500 notional per faded trade (half size).
**Caps:** max 50 open lots book-wide; max 25% of faded trades from
any single wallet — **see "The 50-lot cap did not hold" below:
the cap is broken under partial closes, and the book ran
effectively uncapped (736 open lots at window end).**

## Verdict: FAIL — net-negative after fees, −$41,605.57 on 46,026 trades

The widened universe did what it was supposed to do: it found
THREE eligible wallets (v3 found one) and produced a real book —
**46,026 faded trades**, the first fade book above the 100-trade
gate by two orders of magnitude. And the book lost decisively:
**net −$41,605.57 (gross −$38,074.59, fees $3,530.98), PF 0.60,
win rate 47.7%, expectancy −$0.90/trade**. Ex-top-wallet net is
−$41,642.65 (the top wallet by net is winning-fortunes at
+$37.07 — removing it changes nothing). The headline leg
(net > 0) fails, so the gate fails outright; the trade-count
and ex-top-wallet legs are moot.

The loss is not a close call and not a fee story: gross is
−$38,074.59 before fees. Fading these wallets lost on price,
not on cost. The driver is one wallet:

1. **LB#50 0x524ed67d is the book: 34,780 of 46,026 trades
   (75.6%), net −$40,359.89, PF 0.54.** A hyperactive loser
   (10,283 screen fills, net −$934,302 over 90 days, median
   hold 2.4h, markout 15m −0.00253 — bottom-decile, so it
   passes gate A) whose fills, faded at $500 each, lose
   −$1.16/trade on average. Its 21,974 attempted fade entries
   produced 18,251 filled lots and 34,780 closed trades (lots
   close in many partial takes), 3,020 missed entries (13.7%),
   1,363 skipped exits, 6 position mismatches, and 435 open
   lots at window end (unrealised −$5,829.65). Fading a
   hyperactive wallet does not reproduce its losses as gains:
   the 1h-bar touch test misses 13.7% of entries, exits mirror
   the leader exactly, and the leader's edge (or luck) in the
   sim window runs the other way — the fade is not the mirror
   image of the leader's PnL.
2. **LB#77 0xbd906f69: 11,209 trades, net −$1,282.76, PF 0.92,
   win 51.5%.** A smaller, closer-to-scratch loss (gross
   −$433.25, fees $849.51 — fees are 66% of its net loss).
   2,699/8,943 entries missed (30.2% — the worst miss rate in
   the book), 808 skipped exits, 300 open lots at window end
   with unrealised **+$24,659.76** — the open lots would have
   flipped its realised loss into a large gain if closed at
   window end, which is exactly why the gate scores closed
   trades only: the unrealised number is a snapshot, not a
   result.
3. **winning-fortunes reproduces v3 exactly: 37 trades, net
   +$37.07, PF 1.23** (same fills, same book — the one-day-longer
   sim window changed only its open lot's unrealised PnL,
   −$50.97 vs v3's −$10.33). The v3 scratch is confirmed, not
   extended.

## The 50-lot cap did not hold (new finding — engine bug)

The book ends with **736 open lots** ($368,000 notional at $500
each) despite the 50-lot book-wide cap, and the reported "peak
50" is the cap counter's peak, not the true peak. Root cause, in
the inherited `fade_v3.book` engine (`_FadeEngine.process_fill`,
close portion): `open_total` is decremented on EVERY take,
including PARTIAL takes where the lot stays in the queue with a
reduced size — only a full take removes the lot. Each partial
close therefore leaks one count, and `open_total` drifts below
the true open-lot count. Final arithmetic: 24,247 entries
filled − 46,026 takes = `open_total` of **−21,779**, while the
true open lots are 736. The cap check (`open_total >= 50`) only
bound during brief windows when the counter transiently climbed
to 50 (977 entries capped across LB#50 and LB#77) and was
meaningless the rest of the time. The 25%-share cap never bound
either (0 capped): it needs ≥4 active wallets, and the book has
3 — LB#50 contributed 75% of entries unchecked. **The caps as
implemented do not constrain a hyperactive-wallet book; the
next iteration must count open lots from the queue lengths, not
from a take-decremented counter, and the ex-top-wallet gate —
not the caps — is the only protection that actually held.**
This run's verdict does not depend on the cap: the book lost
−$41,605.57 realised with the cap broken in the direction of
MORE exposure, and the unrealised +$18,779.14 does not rescue
it (closed-trade net − realised + unrealised = −$22,826.43
total, still deeply negative).

## Markout validation (15m-derived vs 5m-derived)

Window 2026-11-22 04:05 → 2026-12-09 14:00 UTC (the only window
where 5m candles exist: BTC/ETH/HYPE 4,988–5,016 5m bars each).
Same sim-window fills, same 15min horizon, two price sources:

**Spearman ρ (15m vs 5m rank): 0.91 over 14 wallets.** This is
the first validation with a real sample (v3: ρ = 1.00 over 3
wallets — perfect but meaningless). Ranks agree strongly, but
magnitudes differ (e.g. LB#43 +0.00394 on 15m vs +0.00161 on
5m; LB#76 +0.00235 vs +0.00363; LB#38 +0.00043 vs −0.00024 —
a sign flip). The 15m grid ranks wallets usefully but its
markout magnitudes are not interchangeable with the 5m grid's;
gate-A decisions near the decile threshold should be read with
that in mind. LB#50 (−0.00104 on 15m vs −0.00076 on 5m) and
LB#77 (−0.00162 vs −0.00178) agree in sign and rough magnitude.

| wallet | 15m 15m-grid | 15m 5m-grid | n |
|---|---|---|---|---|
| V3 momentum | +0.00098 | +0.00050 | 46 |
| winning-fortunes | -0.00020 | -0.00084 | 49 |
| pakhom | -0.00271 | -0.00240 | 462 |
| LB#38 0xcefb139f | +0.00043 | -0.00024 | 29991 |
| LB#43 0xec4a6f59 | +0.00394 | +0.00161 | 6507 |
| LB#47 0x6c2c8c6e | +0.00069 | +0.00095 | 5693 |
| LB#50 0x524ed67d | -0.00104 | -0.00076 | 33513 |
| LB#58 0x4b62652d | +0.00018 | +0.00033 | 16857 |
| LB#62 0x50805e66 | -0.00046 | -0.00030 | 33712 |
| LB#66 0xbc76170c | +0.00038 | +0.00022 | 13221 |
| LB#67 0x1ee7a73c | -0.00077 | +0.00005 | 9521 |
| LB#68 0x3f5fdb24 | +0.00051 | +0.00069 | 14976 |
| LB#76 0x152e41f0 | +0.00235 | +0.00363 | 8117 |
| LB#77 0xbd906f69 | -0.00162 | -0.00178 | 12430 |

(Unscored wallets — fewer than 10 scored fills on either grid —
are omitted from the rank comparison but listed in the run log.)

## Screening table (90d PnL, 15m-window markouts)
| wallet | src | fills | markout 15m (15m) | markout 30m (15m) | gate A | net PnL | gate B | median hold | floors | ELIGIBLE |
|---|---|---|---|---|---|---|---|---|---|---|
| Aaroh | vault | 2344 | -0.00224 | -0.00110 | fail | $4,145 | fail | 27.3h | PASS | no |
| GeorgV Copytrading | vault | 868 | -0.00021 | -0.00085 | fail | $2,685 | fail | 47.6h | PASS | no |
| Queen [Bee] | vault | 4867 | -0.00139 | -0.00475 | fail | $1,400 | fail | 6.8h | PASS | no |
| Kairos Fi | vault | 10601 | -0.00077 | -0.00089 | fail | $5,458 | fail | 31.1h | PASS | no |
| AIQuantPulse | vault | 29097 | 0.00039 | -0.00079 | fail | $57,746 | fail | 67.8h | PASS | no |
| V3 momentum | vault | 8078 | 0.00043 | 0.00027 | fail | $-5,283 | PASS | 5.6h | PASS | no |
| songer1993.hl | vault | 7150 | -0.00043 | -0.00053 | fail | $18,838 | fail | 13.2h | PASS | no |
| winning-fortunes | vault | 3908 | -0.00294 | -0.00230 | PASS | $-24,365 | PASS | 63.9h | PASS | YES |
| Apex Strategy | vault | 1590 | -0.00041 | -0.00014 | fail | $894 | fail | 141.6h | PASS | no |
| pakhom | vault | 7214 | -0.00057 | -0.00071 | fail | $-5,040 | PASS | 37.4h | PASS | no |
| Aquila Chrysaetos | vault | 789 | -0.00153 | -0.00176 | fail | $42,490 | fail | 24.8h | PASS | no |
| Vapor Vault | vault | 482 | unscored | unscored | fail | $198 | fail | 17.8h | PASS | no |
| Black Ops | vault | 5768 | 0.00004 | 0.00002 | fail | $92,333 | fail | 105.0h | PASS | no |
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
| LB#11 0x1f250df5 | leaderboard | 58302 | 0.00046 | 0.00128 | fail | $3,280,138 | fail | 3.1h | PASS | no |
| beatmaker1@proton.me | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| Oven Knight | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#14 0xfc667adb | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#15 0x04889bbf | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#16 0xeeb56331 | leaderboard | 32 | unscored | unscored | fail | $-419 | PASS | none | fail | no |
| LB#17 0xe4c6ae25 | leaderboard | 68 | unscored | unscored | fail | $-8 | PASS | 0.0h | fail | no |
| LB#18 0xe357fa9f | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#19 0xf84d8d38 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#20 0x6355f7cf | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| NMTD -Thank you Jeff | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#22 0x31dea251 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#23 0xbeccae9f | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#24 0xa764f11b | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#25 0x04dbde5c | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#26 0x933ad14e | leaderboard | 3223 | unscored | unscored | fail | $-16 | PASS | 2.8h | PASS | no |
| LB#27 0x862dd8e6 | leaderboard | 77 | -0.00087 | -0.00087 | fail | $-33 | PASS | 0.0h | fail | no |
| LB#28 0x57dd78cd | leaderboard | 1 | unscored | unscored | fail | $-0 | PASS | none | fail | no |
| LB#29 0x856c3503 | leaderboard | 5162 | -0.00029 | -0.00097 | fail | $161,030 | fail | 72.9h | PASS | no |
| LB#30 0xad8be12a | leaderboard | 10 | unscored | unscored | fail | $-0 | PASS | none | fail | no |
| LB#31 0xfc27136e | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#32 0xf71ab4e4 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#33 0xdcb45a89 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| BobbyBigSize | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#35 0xb07856eb | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#36 0x3bcae23e | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#37 0xf58b673c | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#38 0xcefb139f | leaderboard | 922 | -0.00018 | -0.00032 | fail | $-57,318 | PASS | 15.2h | PASS | no |
| LB#39 0xc179e039 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#40 0xdcac85ec | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#41 0x643b713c | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#42 0xe4baa9cd | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#43 0xec4a6f59 | leaderboard | 8884 | -0.00051 | -0.00010 | fail | $-684,737 | PASS | 8.1h | PASS | no |
| LB#44 0xbf732ea0 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| 2 freres 2 fauves | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| ptas2 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#47 0x6c2c8c6e | leaderboard | 23100 | -0.00034 | -0.00043 | fail | $-32,937 | PASS | 2.6h | PASS | no |
| LB#48 0x4e23288c | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#49 0x6ba889db | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#50 0x524ed67d | leaderboard | 10283 | -0.00253 | -0.00096 | PASS | $-934,302 | PASS | 2.4h | PASS | YES |
| Auros | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#52 0x64b766b0 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| Greg | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#54 0x7717a7a2 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#55 0xe1d39d2b | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#56 0xf382f419 | leaderboard | 15736 | 0.00054 | 0.00077 | fail | $44,939 | fail | 2.3h | PASS | no |
| LB#57 0x8e80c4b5 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#58 0x4b62652d | leaderboard | 51698 | 0.00033 | 0.00038 | fail | $-1,181,222 | PASS | 5.3h | PASS | no |
| LB#59 0xcc6b8977 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#60 0x024294c5 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#61 0x68bd85dc | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#62 0x50805e66 | leaderboard | 2336 | 0.00064 | 0.00010 | fail | $-50,471 | PASS | 1.7h | PASS | no |
| LB#63 0x7019197d | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#64 0x577a00a0 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#65 0x54dbc1fb | leaderboard | 41682 | 0.00018 | 0.00003 | fail | $909,278 | fail | 2.2h | PASS | no |
| LB#66 0xbc76170c | leaderboard | 10068 | -0.00063 | -0.00072 | fail | $-260,726 | PASS | 0.9h | fail | no |
| LB#67 0x1ee7a73c | leaderboard | 27626 | -0.00121 | -0.00122 | fail | $-505,591 | PASS | 15.7h | PASS | no |
| LB#68 0x3f5fdb24 | leaderboard | 44102 | -0.00010 | -0.00015 | fail | $-250,770 | PASS | 7.2h | PASS | no |
| LB#69 0xfe7ce058 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#70 0x0b8aa35c | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#71 0x24fb6523 | leaderboard | 57831 | unscored | unscored | fail | $-221,692 | PASS | 4.3h | PASS | no |
| LB#72 0xaeaab54b | leaderboard | 19532 | -0.00056 | -0.00136 | fail | $-3,399,008 | PASS | 89.3h | PASS | no |
| LB#73 0x345e9d43 | leaderboard | 56055 | unscored | unscored | fail | $-39,280 | PASS | 2.3h | PASS | no |
| thank you JEFF | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#75 0xdfa019f8 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#76 0x152e41f0 | leaderboard | 122 | unscored | unscored | fail | $-8 | PASS | none | fail | no |
| LB#77 0xbd906f69 | leaderboard | 21248 | -0.00275 | -0.00348 | PASS | $-492,637 | PASS | 7.0h | PASS | YES |
| LB#78 0xd4c1f7e8 | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |
| LB#79 0xae6446c9 | leaderboard | 36 | unscored | unscored | fail | $30 | fail | 0.0h | fail | no |
| LB#80 0x434f3e0d | leaderboard | 0 | unscored | unscored | fail | $0 | fail | none | fail | no |

## What the table says about the dual gate

* **Gate A passers (3):** winning-fortunes (−0.00294),
  LB#50 (−0.00253), LB#77 (−0.00275). Thresholds: **15min
  −0.002266, 30min −0.001818** (30/95 wallets scored). At
  30min the passers are winning-fortunes (−0.00230) and
  LB#77 (−0.00348) — LB#50 fails at 30min (−0.00096 vs
  −0.001818), so the 15min and 30min gates agree on 2 of 3
  eligible wallets. The decile is less fragile than v3's
  (30 scored vs 20), but still universe-dependent: do not
  compare thresholds across batches.
* **Gate B passers (24):** the widened universe found 24
  net-negative wallets (v3: 12), but only 3 are also
  bottom-decile markout. The overtrader trap is visible
  again: the biggest 90-day losers (LB#72 −$3,398,008,
  LB#58 −$1,181,222, LB#50 −$934,302) are mostly
  markout-positive or near-zero at 15min — good entries, bad
  overall — except LB#50, which is genuinely markout-negative
  and still lost money when faded.
* **Floors bind for 8 wallets:** 5 with no closed round trip
  at all (median hold none), LB#17 and LB#27 with 0.0h median
  holds (sub-1h churn — the floor doing its job), and LB#66
  at 0.9h.
* **65/95 wallets unscored** — 54 leaderboard wallets have
  0 fills in the screen window at all (same failure as v3:
  month-volume ranking selects wallets whose activity sits
  after the screen end), and the rest are altcoin-only flow
  (notably the `xyz:` tokenized-equity flow — see Data
  completeness) or inactive since October.
* **The 30 scored wallets are vault-heavy at the top:**
  all 15 vaults are scored; only 15 of 80 leaderboard
  wallets are. Volume-ranked discovery remains a poor match
  for a historical screen window.

## Fade book

| | |
|---|---|
| Eligible wallets | 3 (winning-fortunes, LB#50 0x524ed67d, LB#77 0xbd906f69) |
| Faded trades | 46,026 (gate needs ≥100) |
| Win rate / PF / expectancy | 47.7% / 0.60 / −$0.90 per trade |
| Gross / fees / net | −$38,074.59 / $3,530.98 / **−$41,605.57** |
| Missed entries | 5,724 / 30,948 attempted (18.5%) |
| Skipped exits (leader closed a pre-window / missed position) | 2,171 |
| Capped entries (open lots / wallet share) | 977 / 0 (see cap bug above — the 977 are transient-counter artifacts, not a binding cap) |
| Open lots at window end | 736 ($368,000 notional, unrealised +$18,779.14) |
| Peak open lots (counter) | 50 (cap 50 — counter peak, NOT the true peak; true peak unknown, ≥736) |
| Position mismatches | 7 |
| Ex-top-wallet net | −$41,642.65 (excluding winning-fortunes, +$37.07 on 37 trades) |

Per wallet:

| wallet | trades | win | PF | gross | fees | net | missed | open lots (unreal.) |
|---|---|---|---|---|---|---|---|---|
| winning-fortunes | 37 | 48.6% | 1.23 | +$40.82 | $3.74 | **+$37.07** | 5/31 | 1 (−$50.97) |
| LB#50 0x524ed67d | 34,780 | 46.4% | 0.54 | −$37,682.16 | $2,677.73 | **−$40,359.89** | 3,020/21,974 | 435 (−$5,829.65) |
| LB#77 0xbd906f69 | 11,209 | 51.5% | 0.92 | −$433.25 | $849.51 | **−$1,282.76** | 2,699/8,943 | 300 (+$24,659.76) |

Notes:

* **LB#50** is a hyperactive loser: 10,283 screen fills in 90
  days, 21,974 attempted fade entries in 21 sim days
  (~1,046/day). Its median hold is 2.4h — above the 1h floor
  but fast enough that the 1h-bar touch test misses 13.7% of
  entries and the leader's exits come in slices (34,780 closed
  trades from 18,251 filled lots). The fade loses −$1.16/trade
  on average: the leader's sim-window fills were good fills
  to fade in theory (markout-negative) and bad fills in
  practice.
* **LB#77** is the closest thing to a working fade in the
  book (PF 0.92, win 51.5%) but still net-negative, and its
  30.2% miss rate is the book's worst — the touch test is the
  binding constraint for fast wallets, not the gate.
* **winning-fortunes** reproduces v3 exactly (37 trades,
  +$37.07): the same fills, the same book. The v3 scratch is
  confirmed; it is 0.08% of this book's trades.

## Data completeness

* Time-paged fetch recovered the full screen window for 95/95
  wallets: cross-check vs plain `userFills` (most recent 2,000):
  **2,006 missing fills across 3 wallets** (of 545,099) —
  LB#16 (7 of 39), LB#40 (1 of 1), and "2 freres 2 fauves"
  (1,998 of 1,998). The last one trades ONLY `xyz:`
  tokenized-equity coins (xyz:COIN, xyz:CRCL, xyz:DELL, ...),
  all in Nov 15–17: its `userFillsByTime` chunks returned
  literal JSON `null` during the run (converted to [] by the
  curl transport — see below), so the paged fetch recorded 0
  fills while plain `userFills` shows 1,998 in-window. A direct
  probe after the run returns its fills normally (the Oct 19 →
  Nov 18 chunk returns fills; the Nov 15–18 sub-chunk returns
  exactly 2,000). No eligibility verdict depends on it: all its
  fills are in coins without candle coverage, so it can never be
  markout-scored or faded (gate A is impossible for it). The
  `null` response is therefore a data-completeness caveat, not a
  verdict risk — but the null→[] conversion can mask transient
  API failures, and the next iteration should retry a null chunk
  as a failure rather than accepting it as empty.
* **3 wallets hit the 120-call budget in the first attempt**
  (LB#11 0x1f250df5 — 58,302 fills; LB#65 0x54dbc1fb —
  41,682; LB#71 0x24fb6523 — 57,831) and were recorded
  unusable; the partial fills were cached BEFORE the budget
  check (`save_cache` precedes the `budget_exceeded` branch
  in `run_backtest.py` — a code-ordering quirk), so the rerun
  loaded those cached partial sets and treated them as
  complete (cached loads bypass the budget check and set
  `truncated=False`). **The final screen sets for these three
  wallets are therefore of unknown completeness, and the
  545,099-fill total is a lower bound.** The plain-`userFills`
  cross-check cannot verify them either: for hyperactive
  wallets the most recent 2,000 fills are all after the
  screen end, so `in_window = 0 / missing = 0` is vacuous.
  Verdict impact is bounded but not zero: LB#11 (net
  +$3,280,138, markout +0.00046 on all 58,302 fills) and
  LB#65 (net +$909,278, markout +0.00018 on 13,031 scored
  fills) fail gate B by huge margins and sit far above the
  −0.002266 markout threshold — missing tail fills would
  have to be both numerous and extremely negative to flip
  either; LB#71 (net −$221,692, gate-B passer) has 0 scored
  fills across 57,831 fills — its flow is entirely
  non-BTC/ETH/HYPE in the markout window — so additional
  fills are very unlikely to be scored. The three eligible
  wallets (winning-fortunes, LB#50, LB#77) are NOT among the
  three partial-cache wallets, and their cross-checks are
  clean (0 missing). Final fetch log as recorded: 95/95
  usable, 0 not-attempted — with the three partial-cache
  loads noted here. Sim fetch: 24/24 gate-B passers usable.
* **No wallet was truncated** (no chunk returned exactly 2,000
  fills with span ≤ 1h in the screen fetch).
* Markout coverage: 30/95 wallets scored (min 20 scored fills,
  winning-fortunes; LB#50 scored on all 10,283 of its fills).
* All 95 wallets were attempted inside the 45-minute screen
  timebox; the sim fetch for the 24 gate-B passers completed
  inside its 20-minute timebox on the rerun (the first attempt's
  10-minute box expired with 7 passers unattempted, incl.
  eligible LB#77 — the crash that forced the fix).

## Caveats (do not skip)

1. **The fade thesis now has a real negative result, not a
   scratch.** 46,026 faded trades, PF 0.60, net −$41,605.57.
   Fading bottom-decile-markout, net-negative wallets lost
   money on price (gross −$38,074.59), not on fees. The
   mirror-image premise — a wallet that loses money must lose
   it in a way the fade captures — does not hold for the
   hyperactive wallets that dominate the book.
2. **The 50-lot cap is broken (see above).** The book ran
   effectively uncapped (736 open lots, $368,000 notional).
   The realised loss is not an artifact of the cap failing —
   more exposure would not have helped a −$0.90/trade book —
   but any future fade book must fix the counter before
   trusting the cap.
3. **The 25%-share cap never bound** (needs ≥4 active
   wallets; the book has 3). LB#50 is 75% of entries. The
   ex-top-wallet gate is the only single-wallet protection
   that functioned, and it fails (ex-top net −$41,642.65).
4. **Volume-ranked discovery is still a poor screen-window
   match.** 54/80 leaderboard wallets have zero screen fills.
   A volume ranking over the SCREEN window itself would screen
   more wallets; the gate never saw leaderboard volume, so the
   failure is coverage, not selection bias in the verdict.
5. **The decile threshold is universe-dependent.** −0.002266
   here vs −0.001593 in batch 59 (20 scored) and −0.006666 in
   batch 58 (35 scored, 10min horizon): different scored sets,
   different horizons. Do not compare thresholds across
   batches; compare eligible sets and books.
6. **Validation is now meaningful (ρ = 0.91, n = 14)** but
   magnitudes differ across grids (LB#38 even flips sign).
   Gate-A decisions near the decile threshold should be read
   with that in mind.
7. **Net PnL is realised-only.** Σ closedPnl − Σ fees excludes
   unrealised PnL on positions still open at Dec 9 14:00 UTC
   (+$18,779.14 on 736 open lots). Closed-trade net + open
   unrealised = −$22,826.43 — still deeply negative, so the
   verdict does not hinge on the realised-only convention.
8. **The `null`→[] conversion in the curl transport can mask
   transient API failures** (see Data completeness). One wallet
   lost 1,998 fills to it; no verdict depends on that wallet.
