# Backtest — slow_copy_v3 (batch 59)

Run 2026-12-08 ~14:22–15:41 UTC. Window: 30 days,
2026-11-08 14:00 → 2026-12-08 14:00 UTC (W1 to Nov 23 14:00).
Ranking input (stated exactly):
`strategies/markout_universe/results.json` (batch 58),
`scores_w2` (Nov 27–Dec 7), 600s + 3600s notional-weighted
markouts. Copy: ALO at leader price, 0.1% slippage cap, $1,000
notional/trade, maker fee 0.015%/leg, exits mirrored exactly,
BTC/ETH/HYPE round trips only (local 1h candles through
Dec 8 13:00 UTC).

## Verdict: FAIL (realized net −$461.95)

- **Eligible: 2/55 screened** (AIQuantPulse, LB#35 0xb07856eb).
  First slow-copy run with a non-empty book: 2,095 copied trades
  (vs 0 in v2, 78 in v1). The gate needs ≥ 100 trades (met),
  median gap < 25% of leader edge, and realized net > 0.
- **Median gap share 10.2% — PASSES on the pooled number, but
  fails per window** (W1 344.5%, W2 129.8%; see Finding 5). The
  gate verdict does not turn on it either way:
- **Realized net −$461.95 after fees — FAILS the net-positive
  test.** Unrealized MTM −$29,468.51 is excluded from the gate
  by design (it is a valuation of 541 open lots, not cash), so
  the blended book net (−$29,930.45) is never quoted as profit
  or loss.

## The book

| | W1 (Nov 8–23) | W2 (Nov 23–Dec 8) | Combined |
|---|---|---|---|
| Copied trades | 566 | 1,529 | 2,095 |
| Filled (both legs) | 91 | 340 | 431 (20.6%) |
| Entry-missed | 279 | 844 | 1,123 (53.6%) |
| Exit-missed (open lots) | 196 | 345 | 541 (25.8%) |
| Median gap $ | 25.55 | 0.30 | 0.47 |
| Median leader edge $ | 7.42 | 0.23 | 4.62 |
| Median gap share | 344.5% | 129.8% | 10.2% |
| Total leader edge $ | 1,565.26 | 12,490.57 | 14,055.83 |
| Fees $ | 56.70 | 153.75 | 210.45 |
| **Realized net $** | **+1,039.48** | **−1,501.43** | **−461.95** |
| Unrealized MTM $ | −23,056.99 | −6,411.52 | −29,468.51 |
| Blended (do not quote) $ | −22,017.50 | −7,912.95 | −29,930.45 |

Per coin (combined): BTC n=414, leader edge −$4,209.22,
realized +$1,612.01, unrealized −$8,381.55. ETH n=109, edge
+$4,218.70, realized +$406.28, unrealized +$1,978.68. HYPE
n=1,572 (75% of trades), edge +$14,046.35, realized −$2,480.23,
unrealized −$23,065.64. The HYPE book is the drag: leaders made
their edge there and the follower failed to capture it.

Miss reasons: entry-missed 1,112 slippage-cap / 11 no-touch;
exit-missed 538 slippage-cap / 3 no-bar. Misses are the cap, not
the touch rule (Finding 3).

Filled trades alone: 180/431 winners (42%), total follower net
−$380.80, median leader edge −$13.72, median gap $0.30 (= 2 ×
$0.15 maker fee — when both legs fill, the follower captures the
leader's edge exactly, minus fees).

## Eligibility funnel (55 screened)

95-wallet universe built (15 vaults + 80 leaderboard, no
leaderboard error). 40 wallets never attempted (25-min fetch
timebox). 482,630 fills fetched. Of the 55 screened:

- 39 have batch-58 ranking data; 27 are 600s-positive; **22 are
  positive at both 600s and 3600s**.
- Of those 22: **2 eligible**, 1 fails the DD gate only (Aaroh),
  16 fail the hold gate (< 4h), 3 fail on zero closes
  (LB#3, LB#4, LB#16 — index-perp wallets that never close
  in-window), 1 fails on zero fetched fills (LB#40 0xc179e039 —
  see Finding 9).

Failure tally across all 53 ineligible (wallets fail several
gates): ranking 10min ≤ 0/missing 28, ranking 1h ≤ 0/missing 27,
median hold < 4h 23, < 10 closes 18, < 50 fills 15, coin
concentration > 80% 13, fresh 10min ≤ 0 10, DD > 2% of volume 4.

The two eligible wallets:

| | AIQuantPulse | LB#35 0xb07856eb |
|---|---|---|
| Fills / closes | 8,885 / 3,729 | 26,826 / 11,304 |
| Rank 600s / 3600s bp | +11.53 / +16.71 | +6.85 / +4.43 |
| Fresh 600s bp (n) | +10.06 (5,144) | +1.04 (26,826) |
| Gross volume $ | 7,073,974 | 94,050,849 |
| Max DD $ (% of volume) | 82,006 (1.16%) | 81,017 (0.09%) |
| v2 ratio (× median fill) | 430.4× | 81.0× |
| Median hold | 37.54h | 8.18h |
| Top coin | HYPE 34.7% | xyz:NVDA 15.9% |
| Cum net PnL (30d) $ | −27,736.78 | +47,443.85 |
| Round trips (all coins) | 7,510 | 20,078 |

Note AIQuantPulse is markout-positive (+11.5/+16.7bp) yet
net-PnL-negative over the same 30 days (−$27,737) — markout
skill and realized PnL are different things, and the copy book
inherits the leader's realized PnL, not its markouts.

## Findings

1. **The robust DD anchor works — and changes the answer.**
   Only 4 of 55 wallets fail the new gate (Aaroh 2.53%,
   pakhom 2.55%, Black Ops 6.84%, Ultron 6.08%), vs 11 of 13
   active wallets under v2's median-fill anchor. The flip is
   starkest where v2 was most wrong: AIQuantPulse 430.4× median
   fill → 1.16% of volume (FAIL → PASS); pakhom 464.9× → 2.55%
   (FAIL → narrow FAIL); LB#35 81.0× → 0.09% (FAIL → PASS).
   Aaroh (2.53%) and pakhom (2.55%) sit just above the 2%
   threshold, which was fixed a priori and is NOT adjusted here.
   The DD gate is no longer the binding screen — the hold gate
   is (Finding 2).
2. **Hold time is now the binding screen.** Of the 22
   markout-positive wallets, 16 fail on median hold alone, with
   holds of 0.02h–1.76h (LB#2: 0.05h, LB#9: 0.23h, NMTD: 0.25h,
   LB#6: 0.02h). The leaderboard's markout-positive wallets are
   overwhelmingly sub-hour holders — exactly the population the
   ledger says is uncopyable from this machine. Markout-positive
   AND slow is rare: 2 of 95 wallets. LB#26 0x933ad14e misses the
   hold bar by 0.19h (3.81h) and fails the 3600s markout too.
3. **Misses are the slippage cap, not the touch rule.** 99% of
   entry misses (1,112/1,123) and 99% of exit misses (538/541)
   trip the 0.1% cap on the next bar's open. In this window —
   which includes the Dec 5–8 crash (BTC $47.6k, ETH $1,446 at
   the Dec 8 13:00 close) — the market routinely moves > 0.1%
   within an hour of a leader fill, so ALO-at-leader-price is
   nearly unfillable. The cap is doing its job (no chasing), and
   the cost is a 54% entry-miss rate.
4. **Exit-missed lots carry the crash.** 541 open lots marked at
   the Dec 8 13:00 close: MTM −$29,468.51 (−$54.47/lot). W1 lots
   average −$117.64 (entered Nov 8–23 at pre-crash prices);
   W2 lots −$18.58. This is a valuation of positions the
   follower is still holding because the exit leg missed — it is
   NOT a realized loss, and it is excluded from the gate. But it
   is the honest shape of the risk: when exits miss in a crash,
   the follower rides the leader's longs down.
5. **The pooled median gap share masks per-window failure.**
   Combined median gap $0.47 / median edge $4.62 = 10.2%, but W1
   is 344.5% and W2 is 129.8% — the two windows have wildly
   different edge distributions (W1 median edge $7.42, W2
   $0.23). Pooling mixes regimes. The gate as specified uses the
   combined number, so the gap test passes; the verdict is FAIL
   on realized net regardless. A future revision should gate on
   the per-window shares (or the worse of the two), not the
   pooled median.
6. **Adverse selection in the fill process.** Filled trades have
   a NEGATIVE median leader edge (−$13.72) and lose −$380.80 in
   total: the trades that fill are the leader's losers, while
   the winners gap away past the slippage cap and go unfilled.
   When both legs do fill, the gap is exactly the $0.30 fees —
   execution is faithful; selection is the problem.
7. **HYPE concentration.** 75% of copied trades are HYPE
   (1,572/2,095). Leaders' HYPE edge (+$14,046) is real, but the
   follower's realized HYPE net is −$2,480 — the edge lives in
   moves the follower misses. The book is effectively a HYPE
   book in a crash window.
8. **Chunk-budget truncation: 6 wallets have partial coverage.**
   LB#11, LB#15, NMTD, LB#23, LB#31, LB#33 hit the 64-chunk
   `userFillsByTime` budget; their fetched fills cover only a
   burst slice of the window (LB#11 Nov 11–14 only, 26,298
   fills; NMTD Dec 4–6 only, 29,956 fills; LB#15 Nov 11–19;
   LB#23 Nov 10–14; LB#31 Nov 30–Dec 4; LB#33 Nov 12–18).
   Their screens (DD, hold, counts) are computed on partial
   data — the four that show "fresh 10min not measurable (0
   fills in 5m retention)" (LB#11, LB#15, LB#23, LB#33) are
   artefacts of this: their fetched fills end before 5m
   retention starts (Nov 21). The 25-min timebox also left 40
   tail leaderboard wallets unattempted. Total live-fetch wall
   time was 4,682s (78 min) vs the 25-min deadline — the fills
   phase hit the timebox and the candle/screening phase took
   ~50 min more (hundreds of per-coin `candleSnapshot` calls
   under rate limiting). The 95-wallet universe does not fit the
   current fetch architecture in one run.
9. **The fills endpoint returns time-varying, inconsistent
   answers for the same wallet + range (data-quality alert).**
   Re-queries after the run, same `userFillsByTime` parameters:
   - LB#2 0xf5d81a13…, W2 (Nov 27–Dec 7): batch-58 counted
     21,195 fills; this run counted 19,295 over 30 days;
     re-query returns **0**, three times in a row. A 24h window
     ending Dec 8 14:00 also returns 0 — while a 20-min window
     (Dec 8 15:30–15:50) returns the 2,000 cap and `userFills`
     (most recent) returns 2,000 fills spanning 15:34–15:43 UTC
     Dec 8: the wallet is trading ≥ 2,000 fills/hour RIGHT NOW.
   - 0xc179e039… (LB#40 in this run): batch-58 counted 34,022
     fills in W2; this run fetched **0** (3 chunks, no errors);
     re-query returns 2,000 (capped) for Nov 28–Dec 8 and 0 for
     the earlier chunks.
   The pattern is consistent with the endpoint serving roughly
   the wallet's most recent ~N fills and then filtering by the
   requested range — NOT a true time-range query for hyperactive
   wallets (and possibly with rate-limit empty responses on top).
   Consequence: fill counts are lower bounds and time-dependent;
   0-fill screens (11 wallets) may be false negatives; the two
   eligible wallets passed on data that was returned, but their
   counts may also be partial. AIQuantPulse looks reliable
   (8,885 fills over 30d vs 6,240 over the 20 days batch-58
   covered; 9 chunks, no truncation). LB#35 is near-complete
   (26,826 vs 26,889 in batch-58's W2 alone; 57 chunks, no
   truncation). The gate verdict stands as computed on the data
   as fetched; the caveat is about coverage, not about the
   arithmetic. Future runs should cross-check a 0-fill screen
   against `userFills` (most recent) before trusting it, and
   should re-query hyperactive wallets.
10. **The ranking input's label shift worked.** The live
    leaderboard re-ranked between batch 58 and this run
    (e.g. 0x933ad14e moved LB#25 → LB#26, 0x04dbde5c LB#26 →
    LB#25); ranking lookup by address prefix found every
    re-ranked wallet's batch-58 row. No wallet failed the
    ranking gate on a label mismatch.

## Limitations

- Ranking input (batch-58 W2, Nov 27–Dec 7) overlaps the copy
  window's last 10 days — in-sample for the tail.
- Trades are not labeled by leader wallet in the ledger, so the
  book cannot be attributed per wallet (AIQuantPulse vs LB#35)
  from `backtest_results.json` alone — a v4 fix.
- Only BTC/ETH/HYPE round trips are copied (2,095 in-scope vs
  25,493 out-of-scope, mostly LB#35's xyz:*/stock-index flow and
  AIQuantPulse's alt flow). The out-of-scope flow is where most
  of both leaders' activity lives; the book judges only the
  three-coin slice.
- Max drawdown is fills-only (open positions not marked), so a
  lower bound on the true drawdown.
- Markouts use candle closes, not mids; no 10s number is ever
  reported.
- Exit-missed trades are marked at the window-end 1h close — a
  valuation, not a trade; no exit fee is charged on the mark.
