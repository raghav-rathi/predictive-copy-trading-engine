# slow_copy_v4 — BACKTEST (batch 60, 2026-12-09)

## Question

Batch 59's slow_copy_v3 failed on the follower gap: 20.6% fill rate
(431/2,095) and "follower fills the losers, misses the winners". v4
fixes three things: (a) a wallet-labeled gap ledger, (b) fills-first
gating (fill feasibility BEFORE markout ranking), and (c) an ALO
queue-position fill model — **trade-through, never touch-fill**
(grounded in Albers et al. arXiv:2502.18625 and the stratmill
queue-sim note). Does the slow-copy book pass its gate this time?

## Window, universe, and cost model

| Item | Value |
|---|---|
| Copy window | 2026-11-09 14:00 UTC → 2026-12-09 14:00 UTC (30 days), halves at Nov 24 14:00 UTC |
| Universe | 15 vaults + top-80 leaderboard by 30d volume = 95 wallets; **51 attempted, 44 not attempted** (25-min fetch timebox expired at LB#36) |
| Ranking | This batch's `strategies/markout_v2/results.json` (10-day W1/W2 + replication R1/R2) |
| Sizing | $1,000/trade, ALO at leader price or better, 0.1% slippage cap, exits mirrored exactly, patience 3 bars |
| Fees | Maker 0.015%/leg = $0.15/leg on $1,000 (filled trades pay $0.30 round trip) |
| Candles | Local 1h `data/candles/{BTC,ETH,HYPE}_1h.csv` (6,472/6,472/6,470 bars, through Dec 9 13:00 UTC); only BTC/ETH/HYPE round trips are in scope |
| Fetch | 1,617.7 s (deadline 25 min); curl transport (see markout_v2 BACKTEST — urllib truncates large responses in this environment) |

## Eligibility (fills-first order) — 1 of 51 eligible

Only **AIQuantPulse** passed every gate:

| Wallet | Fills | Closes | Med hold | Fill rate | 600s W1/W2 | 300s W2 | 60s R2 | DD/vol | Top coin |
|---|---|---|---|---|---|---|---|---|---|
| AIQuantPulse | 8,810 | 3,674 | 37.61h | 46.8% | +6.4 / +10.1 | +5.4 | +0.2 | 1.1% | HYPE 34% |

The fills-first screen did its job — it is the markout gate that
killed nearly everyone else. The most common failure reasons across
the 51 screened:

- **Markout-negative in W2** (the binding reason for most): Queen
  300s −9.11, winning-fortunes 600s −12.74 / 300s −21.75, pakhom
  600s −34.32, Apex 300s −2.75, V3 momentum 300s −8.86, Black Ops
  600s −21.72, Ultron 600s −10.81. Markout_v2's own verdict was
  FAIL; the ranking it hands v4 is mostly negative, so v4's
  markout gate correctly rejects most of the universe.
- **Median hold < 4h**: GeorgV 1.35h, songer 1.04h, LB#6 0.02h,
  LB#9 0.27h, LB#23 0.14h, LB#32 0.44h, LB#24 1.28h, LB#31 3.12h,
  BobbyBigSize 0.34h, LB#36 0.34h. The fast-trader exclusion is
  doing real work — 10 wallets fail on hold alone.
- **Coin concentration > 80%**: songer BTC 88%, Black Ops BTC 100%,
  Ultron BTC 100%, LB#6 BTC 100%, LB#4 @107 91%.
- **Dollar DD > 2% of volume**: Aaroh 2.53%, pakhom 2.53%, Black
  Ops 9.45%, Ultron 4.55%.
- **Too few in-scope round trips (< 20)**: LB#29 (115.01h median
  hold but 0 in-scope trips — its volume is xyz:XYZ100, no local 1h
  candles), LB#35 (0 in-scope), LB#26 (7 in-scope, mostly @107).
  These wallets trade coins this book cannot price; they are
  excluded, not missed.
- **Zero fills in this fetch**: Kairos Fi, Vapor Vault, LB#1, LB#2,
  LB#5, LB#7, LB#8, LB#10, LB#18–LB#20, LB#25, LB#28. (LB#22
  returned 0 fills here but 4,000 in markout_v2's fetch hours
  earlier — see the time-variance note below.)

## The book (AIQuantPulse only)

| | W1 (Nov 9–24) | W2 (Nov 24–Dec 9) | Combined |
|---|---|---|---|
| Round trips (in scope) | 533 | 1,602 | **2,135** |
| Filled (both legs) | 222 | 777 | **999 (46.8%)** |
| Entry-missed | 188 | 374 | 562 |
| Exit-missed (open lots) | 123 | 451 | 574 |
| Median gap | $0.30 | $0.30 | **$0.30** |
| Median leader edge | $4.70 | $7.04 | **$6.91** |
| Median gap share | 6.4% | 4.3% | **4.3%** |
| Total leader edge | −$1,240.06 | +$18,682.15 | **+$17,442.09** |
| Fees | $85.05 | $300.75 | **$385.80** |
| Filled-frame net | −$5,045.42 | −$1,749.29 | **−$6,794.71** |
| Open-lot entry fees | −$18.45 | −$67.65 | −$86.10 |
| Exit-fee reserve | $18.45 | $67.65 | $86.10 |
| **Realized net** | **−$5,063.87** | **−$1,816.94** | **−$6,880.81** |
| Unrealized MTM (excluded) | −$1,510.18 | +$13,805.40 | +$12,295.22 |

Filled-frame stats: win rate 40.8%, PF 0.745, expectancy −$6.80/trade,
max win +$141.99, max loss −$193.11. Filled by coin: HYPE 713, BTC
223, ETH 63.

Exit-fee reconciliation (the v3 gap, closed): realized = filled-frame
net + open-lot entry fees, i.e. −$6,880.81 = −$6,794.71 + (−$86.10 =
574 open lots × $0.15). The $86.10 exit-fee reserve is carried
separately and never charged to realized. Identity holds in both
windows. This reproduces v3's arithmetic exactly (v3: −$461.95 =
−$380.80 + 541 × −$0.15).

## Gate verdict: FAIL

- Gap gate: **PASS** — median gap share 4.3% < 25% (W1 6.4%, W2
  4.3%, both < 25% with ≥20 trades).
- Net-positive gate: **FAIL** — realized net −$6,880.81 after fees.
- Overall: **FAIL**.

## The result that matters: selection, not the gap

The gap gate passing while the book loses −$6,880.81 is the finding.
The median gap is $0.30 — exactly the $0.30 round-trip maker fee —
because an ALO fill at the leader's price has no price gap by
construction. The gap metric measures price slippage on filled
trades; it does not measure WHICH trades fill. The selection is
where the money goes:

| | n | Leader edge (total) | Leader edge (mean) | Leader win rate |
|---|---|---|---|---|
| Filled (both legs) | 999 | −$6,495.01 | **−$6.50** | 41.5% |
| Entry-missed | 562 | +$15,310.40 | +$27.24 | — |
| Exit-missed | 574 | +$8,626.70 | +$15.03 | — |
| **Missed (total)** | **1,136** | **+$23,937.10** | **+$21.07** | **66.2%** |
| All trips | 2,135 | +$17,442.09 | +$8.17 | 54.7% |

**Selection gap: $27.57 per trip** (missed mean +$21.07 minus filled
mean −$6.50). The follower fills the losers and misses the winners —
the same failure v3 found, now quantified under the stricter
trade-through model. The mechanism is the queue: a buy fills only
when the price trades THROUGH the leader's entry (i.e. falls below
it — an adverse move after the leader bought); an exit fills only
when the price trades through the exit level. The fills are
adversely selected by construction of the ALO queue, exactly as
Albers et al. predict for back-of-queue fills. The 46.8% fill rate
(999/2,135) is far above v3's 20.6%, so the fill model is NOT the
binding constraint — selection is.

Two related findings:

1. **Touch vs trade-through makes no difference here.** The
   diagnostic touch-model both-legs fill rate is IDENTICAL to the
   trade-through rate for every wallet (AIQuantPulse 46.79% =
   46.79%, GeorgV 69.81% = 69.81%, Queen 52.65% = 52.65%). On 1h
   bars with a 3-bar patience window, a touch within the window is
   always followed by a trade-through within the window (exact
   price equality is measure-zero). v3's touch-fill rule therefore
   did not overstate v3's fill rate — the v3→v4 fill-rate jump
   (20.6% → 46.8%) comes from the different wallet (AIQuantPulse
   vs v3's two wallets) and the wider window, not the fill rule.
2. **The unrealized MTM is a trap.** The 574 exit-missed lots carry
   +$12,295.22 of paper MTM — the book would look +$5,414.41
   blended. Those are positions the follower still holds because
   the exit never filled; they are not profits, and the exit-fee
   reserve ($86.10) is the only honest charge against them. The
   gate correctly excludes MTM.

## Transport and data caveats

- **Time-variance is alive across attempts.** Same wallet, same
  range, different counts: LB#22 fetched 4,000 fills in
  markout_v2's run and 0 fills in this run (chunks=3, errors=0 —
  the fetch "succeeded"); LB#10 fetched 2,000 in markout_v2 run 4
  and 0 in run 5 and 0 here; LB#3 fetched 12,676 in markout_v2's
  20-day window but 11,518 in this run's 30-day window (fewer fills
  in a WIDER window). Fill counts are lower bounds and
  attempt-dependent; the 44 not-attempted wallets (LB#37–LB#80,
  incl. Auros, Greg, LB#43, LB#44, LB#47) were never screened, so
  the eligible set is conditional on the fetch order and timebox.
- **Timed-out wallets are W1-biased.** The 11 markout_v2 timeouts'
  fills skew early-range; v4's own fetch hit the 25-min deadline
  at LB#36, so the tail of the universe is unscreened.
- **In-sample ranking tail.** The markout_v2 ranking overlaps the
  copy window's last 20 days — the same caveat as v3. The ranking
  gate is a weak filter here (markout_v2 itself FAILED), and v4
  treats it as such.

## Verdict

**FAIL.** The gap gate passes (4.3% < 25%) and the fill rate more
than doubles v3's (46.8% vs 20.6%), but the book loses −$6,880.81
realized on 999 filled trades because the fills are adversely
selected (filled mean −$6.50 vs missed mean +$21.07, a $27.57/trip
selection gap). The trade-through ALO model does not fix the
follower gap — it confirms the gap is selection, not execution
slippage. The copy thesis, already on probation after markout_v2's
FAIL, now fails its last leg: the only wallet that passes
fills-first + markout + hold + DD + concentration still loses
money when copied slowly as a maker. Recommendation for the ledger:
**close the copy thesis** (or demand a fundamentally different
mechanism — e.g. copying only exits, or a fill model that waits for
a retest — before any further copy book). Do not re-run this book
with a different wallet and call it a new test.

## Reproducibility

- `python3 strategies/slow_copy_v4/run_backtest.py` (ranking
  defaults to `strategies/markout_v2/results.json`; log:
  `/tmp/slow_copy_v4_run.log`; exit 0, fetch 1,617.7 s).
- `results.json` holds the full eligibility table (51 screened),
  the 2,135-trade ledger with per-trade wallet/coin/status/gap,
  per-window and per-wallet gap tables, and the gate verdict.
- Tests: `python3 -m unittest discover -s strategies/slow_copy_v4
  -t .` — 30/30 green, offline, no network.
