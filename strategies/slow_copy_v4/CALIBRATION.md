# Calibration — slow_copy_v4 (batch 60)

Thresholds fixed a priori (before the live run). Nothing below
was tuned to the run's output, and no parameter was adjusted
after seeing any number.

## Fixed before the run

| Choice | Value | Why |
|---|---|---|
| Window | 2026-11-09 14:00 → 2026-12-09 14:00 UTC (30 days, halves at Nov 24 14:00) | Same 30-day lookback as v3, shifted one day forward to end at the shared window end (Dec 9 14:00 UTC) |
| Universe | 15 vaults + top-80 leaderboard by 30d volume | Same as v3 (95 wallets) |
| Gate order | Counts → hold → fill rate → concentration → markout ranking → drawdown | Fills-first (v3's lesson): fill feasibility is screened before markout ranking is even consulted |
| Min fills / closes | >= 50 fills, >= 10 realized closes | Unchanged from v2/v3; without closes there is no hold or DD |
| Median hold | >= 4h (FIFO-paired round trips) | Ledger rule (uncopyable-fast-trader screen), unchanged |
| Expected ALO fill rate | >= 15% both-legs under the trade-through model; >= 20 in-scope round trips to estimate | NEW in v4. v3 realized 20.6% both-legs under the LOOSER touch model; a wallet whose trade-through rate is below 15% is not fillable at a useful rate. The 15% floor is below v3's realized touch rate on purpose — the trade-through model is stricter per bar, and the floor must not assume the stricter model beats the looser one's realized rate |
| Fill model | 3-bar patience, strict trade-through (`low < L` / `high > L`), 0.1% cap per bar, touch never fills | Grounded in Albers et al. (arXiv:2502.18625) + stratmill queue-sim note; see fill_model.py. 3 bars because the leader holds >= 4h median, so a 3h entry wait is consistent with slow copying |
| Coin concentration | No coin > 80% of notional volume | Unchanged from v2/v3 |
| Markout ranking | markout_v2 (this batch): 600s > 0 in BOTH 10-day windows, 300s > 0 in W2, 60s > 0 in replication R2 when measurable (>= 10 fills in each half) | 600s persistence is the load-bearing gate (the follower holds >= 4h); 60s is a recency check, gated only when measurable because 1m coverage is Dec 5–9 only |
| Dollar DD | <= 2% of 30-day gross fill volume | v3's robust anchor (order-splitting-invariant), unchanged. The 2% threshold was fixed a priori in v3 and is NOT adjusted here |
| Copy size / fees | $1,000/trade, maker fee 0.015%/leg ($0.15/leg) | Unchanged from batches 57–59 |
| Gate | >= 100 copied trades AND pooled median gap < 25% of median leader edge AND each window's median gap share < 25% (windows with >= 20 trades) AND realized net > 0 | v2/v3 gate PLUS the per-window condition (v3 finding 5: the pooled median masked per-window failure) |
| Fetch timebox | 25 min | Same as v3 |

## No PnL tuning

No threshold, window, or wallet filter was chosen to maximise
any PnL, fill rate, or gap share in this run. The 15% fill-rate
floor and the per-window gap condition are set from v3's
measured failures (20.6% realized fill rate under touch; W1
344.5% / W2 129.8% gap shares), not from this run's output.
The trade-through model is strictly more conservative than
the touch model it replaces — a tuned report would have kept
the looser model.

## The v3 exit-fee reconciliation (fixed arithmetic, not a choice)

v3 reported realized net −$461.95 and filled-frame net
−$380.80. The difference is $81.15 = 541 × $0.15 — the
entry-leg maker fees on v3's 541 exit-missed (open) lots,
charged to realized net but absent from the filled-frame
subtotal. v4's ledger exposes this split as fields
(`filled_frame_net_usd`, `open_lot_entry_fees_usd`,
`exit_fee_reserve_usd`) with an `identity_holds` check
(realized == filled-frame + open-lot entry fees), so the
identity never again needs reconstructing by hand. The exit
fees still to pay on open lots ($0.15 × n) are carried as a
reserve — a liability against the MTM, not a charge to
realized net.

## Limitations (read before quoting any number)

1. **Ranking input overlaps the copy window.** markout_v2's
   windows (Nov 19–Dec 9) overlap the copy window's last 20
   days — in-sample for the tail, same caveat as v3.
2. **Fill-rate estimation is in-sample too.** The expected
   fill rate is estimated on the same round trips the book
   then copies. It screens wallets, it does not predict the
   next 30 days' fill rate.
3. **Trade-through is a proxy, not a measurement.** 1h
   candles cannot see volume-at-price or the true queue
   ahead. The model assumes the follower is at the back of
   the queue (strict trade-through required); a follower with
   better queue position would fill more often. The direction
   (more conservative than touch) is what the evidence
   supports.
4. **3-bar patience is a choice, not a measurement.** A
   longer patience window would fill more legs (and wait
   longer into the leader's hold); a shorter one fewer. 3
   bars is fixed a priori from the >= 4h median hold, not
   tuned.
5. **`userFillsByTime` time-variance.** Fill counts are
   lower bounds and time-dependent (batch-59 finding 9);
   0-fill screens may be false negatives. The 25-min
   timebox may leave tail wallets unattempted.
6. **Only BTC/ETH/HYPE round trips are copied.** The
   out-of-scope flow (mostly alts and xyz:* stocks) is where
   most of both leaders' activity lives in v3; the book
   judges only the three-coin slice.
7. **Max drawdown is fills-only** (open positions not
   marked), so a lower bound on the true drawdown.
8. **Exit-missed lots carry the window-end mark.** Open lots
   are marked at the Dec 9 13:00 close — a valuation, not a
   trade. In a crash window the MTM can dominate the
   blended number; it is excluded from the gate by design.
9. **FIFO pairing is an approximation.** Hyperliquid fills
   carry no position id; lots are paired purely by time order
   per coin. A wallet that flips a coin without an
   intervening close pairs oldest-first.
