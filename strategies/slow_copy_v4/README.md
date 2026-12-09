# Slow-copy paper book v4 (batch 60, ledger experiment #3)

Copy only slow, skilled leaders — as a maker — with a
wallet-labeled follower-gap ledger and a queue-aware ALO fill
model.

## Why

Batch 59's `slow_copy_v3` was the first slow-copy run with a
non-empty book (2 eligible wallets, 2,095 copied trades) — and
it failed on realized cash (−$461.95) because the follower
could not fill: 20.6% both-legs fill rate (431/2,095), the
follower filled the losers and missed the winners past the
0.1% slippage cap (99% of misses were cap trips), and the
pooled median gap (10.2%) hid per-window failure (W1 344.5% /
W2 129.8%) and could not attribute the gap to a wallet. This
version fixes all three:

1. **Wallet-labeled gap ledger** — every copied trade and
   every gap is attributed to its wallet.
2. **Fills-first gating order** — wallets are screened by fill
   feasibility (median hold ≥ 4h AND expected ALO fill rate)
   BEFORE markout ranking. An edge that cannot be followed is
   not an edge.
3. **Queue-aware trade-through fill model** — replaces v3's
   touch-fill (`low <= limit`) with strict trade-through
   (`low < L` / `high > L` within 3 bars). A touch is not a
   fill: the follower joins at the back of the queue at the
   leader's price, and the queue ahead absorbs a touch.
   Grounded in Albers et al. (arXiv:2502.18625, fill
   probability vs post-fill returns by queue position) and
   the stratmill queue-sim note
   (https://stratmill.com/blog/your-limit-order-didnt-fill/).

## Mechanism

1. **Screen** 95 wallets over 2026-11-09 14:00 → 2026-12-09
   14:00 UTC, two 15-day halves, in fills-first order (see
   `eligibility.py` and `CALIBRATION.md`):
   - >= 50 fills, >= 10 realized closes;
   - median hold >= 4h (FIFO-paired round trips);
   - expected ALO fill rate >= 15% (both legs) under the
     trade-through model on the wallet's in-scope round trips
     (>= 20 needed to estimate);
   - no single coin > 80% of notional volume;
   - markout_v2 ranking (this batch): 600s markout > 0 in
     BOTH 10-day windows, 300s > 0 in W2, and 60s > 0 in the
     replication R2 when measurable;
   - dollar drawdown <= 2% of the wallet's 30-day gross fill
     volume (v3's robust anchor, unchanged).
2. **Copy** each eligible wallet's completed round trips on
   BTC/ETH/HYPE only (the local 1h candle cache), at a fixed
   $1,000 notional per copied trade. Entries are ALO at the
   leader's fill price or better: the trade fills iff a 1h bar
   within 3 bars trades strictly through the leader price,
   subject to a 0.1% slippage cap on each bar's open. Exits
   mirror the leader's exit fill exactly, same rule. A missed
   leg costs nothing but counts in the gap. See `book.py` and
   `fill_model.py`.
3. **Ledger** (`gap_ledger.py`): per copied trade, leader gross
   edge vs follower realized net, attributed per wallet.
   **Realized and unrealized are reported separately**, and
   the exit-fee split is explicit: realized net = filled-frame
   net + open-lot entry fees (−$0.15 × open lots), with the
   exit fees still to pay on open lots carried as a separate
   reserve ($0.15 × open lots) — never charged to realized,
   never hidden. This reconciles v3 exactly: v3 realized
   −$461.95 = filled-frame −$380.80 + (−$81.15 = 541 × $0.15).

## Gate

PASS iff >= 100 copied trades AND pooled median gap < 25% of
the median leader edge AND each window's median gap share < 25%
(windows with >= 20 trades; v3 finding 5 — the pooled median
masked per-window failure) AND the book is net-positive after
fees **on a realized basis**. Fewer than 100 copied trades is
INCONCLUSIVE. Zero eligible wallets is an eligibility-gate
outcome, not a win/loss.

## Verdict: FAIL

See BACKTEST.md for the real numbers. Headline: **1 of 51 wallets
eligible (AIQuantPulse only); gap gate PASSES (median gap share
4.3% < 25%) but the book loses −$6,880.81 realized** on 999 filled
trades (PF 0.745, WR 40.8%, expectancy −$6.80/trade). The fills are
adversely selected: filled mean −$6.50/trip vs missed mean +$21.07
(selection gap $27.57/trip). Fill rate 46.8% (vs v3's 20.6%) —
execution is not the binding constraint; selection is. Touch vs
trade-through fill rates are identical on 1h bars. 44 wallets never
attempted (25-min fetch timebox).

## Files

| File | Role |
|---|---|
| `fill_model.py` | Queue-aware trade-through ALO fill model (3-bar patience, strict trade-through, per-bar slippage cap) + touch-model diagnostic + fill-rate estimator |
| `book.py` | Copy simulation with wallet labels (trade-through model; rest unchanged from batches 57–59) |
| `eligibility.py` | Fills-first wallet screening: counts, hold, fill rate, concentration, markout_v2 ranking, gross-volume DD gate |
| `gap_ledger.py` | Wallet-labeled gap ledger with the realized/unrealized split, exit-fee reconciliation, and the per-window gate |
| `run_backtest.py` | Live-fetch runner (only module that hits the network): universe build + `userFillsByTime` paging + screening + simulation |
| `test_slow_copy_v4.py` | 30 unit tests, no network (synthetic fills/candles/rankings) |
| `results.json` | Full eligibility table, fetch metadata, ledgers, gate verdict |
| `README.md` | This file |
| `BACKTEST.md` | Real numbers from the run |
| `CALIBRATION.md` | Every threshold + why |

## Usage

From the repo root:

    python3 strategies/slow_copy_v4/run_backtest.py

Tests (offline):

    python3 -m unittest discover -s strategies/slow_copy_v4 -t .

## Sources

- Repo ledger: `AGENTS.md` — research review 2026-12-06, "Next
  experiments" #3; batch-59 `slow_copy_v3` record and findings.
- This batch's markout ranking:
  `strategies/markout_v2/results.json` (`scores_w1` / `scores_w2`
  300s/600s, `scores_r1` / `scores_r2` 60s replication).
- Zhai, "Public Trader Identity: Adverse Selection and Return
  Predictability" (Baruch, Aug 2026),
  https://arxiv.org/pdf/2608.04373v2.pdf — markout definitions
  and the persistence result.
- Albers et al., "Fill Probability and Adverse Selection in
  Limit Order Markets" (arXiv:2502.18625) — queue position vs
  fill probability and post-fill returns; back-of-queue fills
  are adversely selected.
- stratmill, "Your limit order didn't fill",
  https://stratmill.com/blog/your-limit-order-didnt-fill/ —
  touch is not a fill; model fills as trade-through of the
  limit price within N bars.
- Hyperliquid public REST: `userFillsByTime` (time-paged),
  `candleSnapshot` (5m/1m candles for markouts, ~5,000-bar
  retention per interval); leaderboard static file
  `stats-data.hyperliquid.xyz/Mainnet/leaderboard`.

## Known limitations

- `userFillsByTime` returns at most ~2,000 fills per call: chunks
  are subdivided on hitting the cap (this run: see results.json
  fetch log). The 25-minute fetch timebox may leave tail
  leaderboard wallets unattempted — recorded as `not_attempted`,
  never as zero-fill failures.
- `userFillsByTime` returns time-varying answers for the same
  wallet + range (batch-59 finding 9): fill counts are lower
  bounds and time-dependent; 0-fill screens may be false
  negatives. This run's ranking comes from markout_v2's own
  fetch, which re-queries three 24h slices twice (see its
  BACKTEST.md).
- Ranking input (markout_v2, Nov 19–Dec 9) overlaps the copy
  window's last 20 days — in-sample for the tail.
- Only BTC/ETH/HYPE round trips are copied: the fill model needs
  1h bars and the local cache covers only those three coins.
  Other-coin round trips are excluded and counted, not missed.
- Max drawdown is fills-only (open positions not marked to
  market), so it is a lower bound on the true drawdown.
- Markouts use candle closes, not mids — a 1m candle cannot
  resolve a 10s markout, so no 10s number is ever reported.
- Exit-missed trades are marked at the window-end 1h close — a
  valuation, not a trade; no exit fee is charged on the mark.
  The exit fee still to pay is carried as a reserve (see the
  ledger), not charged to realized net.
- The trade-through model is a candle-level proxy for queue
  behaviour: it cannot see volume-at-price or the true queue
  ahead. It is strictly more conservative than touch-fill (a
  touch never fills), which is the direction the evidence
  points — but it is still a model, not a measurement.
