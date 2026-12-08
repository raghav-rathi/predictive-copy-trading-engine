# Slow-copy paper book v3 (batch 59, ledger experiment #3)

Copy only slow, skilled leaders — as a maker — and log the follower
gap itself as the primary metric.

## Why

Batch 58's `slow_copy_v2` was INCONCLUSIVE: 0/15 eligible under
its dollar-drawdown gate (`max DD <= 5x the wallet's median fill
notional`), and the v2 report itself diagnosed the failure — the
median-fill anchor is fragile to order-splitting (songer/pakhom
median fills are ~$31, so modest drawdowns read as 58x/470x).
This version advances ledger experiment #3 with three changes: a
**robust dollar-drawdown gate anchored on the wallet's 30-day
gross fill volume** (order-splitting-invariant by construction),
a **95-wallet universe** (15 vaults + top-80 leaderboard by 30-day
volume), and a **ranking input that covers that universe**
(batch 58's `markout_universe/results.json`, W2).

## Mechanism

1. **Screen** 95 wallets over 2026-11-08 14:00 → 2026-12-08
   14:00 UTC, two 15-day halves. A wallet is copy-eligible iff ALL
   of:
   - batch-58 W2 markout ranking positive at 10min (600s) AND 1h
     (3600s) (`strategies/markout_universe/results.json`,
     `scores_w2`, Nov 27–Dec 7);
   - fresh 10min markout (5m candles) > 0, when ≥ 20 fills are
     measurable;
   - **dollar drawdown ≤ 2% of the wallet's 30-day gross fill
     volume** (worst peak-to-trough slide of the cumulative
     net-PnL curve, in dollars — see CALIBRATION.md for the
     definition and why the median-fill anchor failed);
   - median hold ≥ 4h (FIFO-paired round trips);
   - ≥ 50 trades in the lookback, ≥ 10 realized closes;
   - no single coin > 80% of notional volume.
   See `eligibility.py` and `CALIBRATION.md`.
2. **Copy** each eligible wallet's completed round trips on
   BTC/ETH/HYPE only (the local 1h candle cache), at a fixed
   $1,000 notional per copied trade. Entries are ALO at the
   leader's fill price or better: the trade fills iff the NEXT 1h
   bar's range touches the leader price, subject to a 0.1%
   slippage cap on the bar's open. Exits mirror the leader's exit
   fill exactly, same rule. A missed leg costs nothing but counts
   in the gap. Mechanics unchanged from batch 57/58 — `book.py`
   re-exports `slow_copy_book.book`. See `book.py`.
3. **Ledger** (`gap_ledger.py`): per copied trade, leader gross
   edge (leader exit − leader entry, signed, on $1,000 notional)
   vs follower realized net. **Realized and unrealized are
   reported separately**: realized net is cash actually banked
   (filled trades, plus exit-missed trades' entry fee only);
   unrealized MTM is the open lots' mark-to-market at the
   window-end close. The two sum to the blended book net, which
   is reported under that name and never quoted as profit.

## Gate

PASS iff median gap < 25% of the leader's per-trade gross edge
over ≥ 100 copied trades AND the book is net-positive after fees
**on a realized basis**. Fewer than 100 copied trades is
INCONCLUSIVE (sample too small to judge). Zero eligible wallets
is an eligibility-gate outcome, not a win/loss.

## Verdict: FAIL (realized net −$461.95 on 2,095 copied trades)

**Run 2026-12-08 ~14:22–15:41 UTC — 2/55 eligible
(AIQuantPulse, LB#35 0xb07856eb), 2,095 copied trades, realized
net −$461.95, unrealized MTM −$29,468.51 (excluded from the
gate).** The robust gross-volume DD gate works — only 4 of 55
wallets fail it (vs 11 of 13 under v2's median-fill anchor), and
it flips AIQuantPulse from v2's 430× FAIL to 1.16% PASS. But the
hold gate is now the binding screen (16 of 22 markout-positive
wallets hold < 4h), and the book fails on realized cash: median
gap share 10.2% passes pooled (but 344.5% in W1 and 129.8% in
W2), filled trades lose −$380.80 with a negative median leader
edge (−$13.72) — the follower fills the losers and misses the
winners past the 0.1% slippage cap (99% of misses are cap trips).
Data-quality alert: `userFillsByTime` returns time-varying
answers for hyperactive wallets (LB#2: 21,195 → 0 on re-query),
so fill counts are lower bounds. Full numbers in BACKTEST.md.

## Files

| File | Role |
|---|---|
| `eligibility.py` | Wallet screening: batch-58 ranking input, fresh markouts, gross-volume DD gate, hold/count/concentration |
| `book.py` | Copy simulation — re-export of `slow_copy_book.book` (mechanics unchanged from batch 57/58) |
| `gap_ledger.py` | Per-trade gap ledger with the realized/unrealized split and the realized-basis gate (re-export of v2) |
| `run_backtest.py` | Live-fetch runner (only module that hits the network): universe build + `userFillsByTime` paging + 5m/1m candle caches |
| `test_slow_copy_v3.py` | 33 unit tests, no network (all HTTP mocked / synthetic data) |
| `backtest_results.json` | Full eligibility table, fetch metadata, ledgers, gate verdict |
| `README.md` | This file |
| `BACKTEST.md` | Real numbers from the run |
| `CALIBRATION.md` | Every threshold + why |

## Usage

From the repo root:

    python3 strategies/slow_copy_v3/run_backtest.py

Tests (offline):

    python3 -m unittest discover -s strategies/slow_copy_v3 -t .

## Sources

- Repo ledger: `AGENTS.md` — research review 2026-12-06, "Next
  experiments" #3; batch-58 `slow_copy_v2` record.
- Batch-58 markout ranking:
  `strategies/markout_universe/results.json` (`scores_w2`,
  Nov 27–Dec 7; 600s + 3600s notional-weighted markouts).
- Zhai, "Public Trader Identity: Adverse Selection and Return
  Predictability" (Baruch, Aug 2026),
  https://arxiv.org/pdf/2608.04373v2.pdf — markout definitions
  and the persistence result.
- Hyperliquid public REST: `userFillsByTime` (time-paged),
  `candleSnapshot` (5m/1m candles for markouts, ~5,000-bar
  retention per interval); leaderboard static file
  `stats-data.hyperliquid.xyz/Mainnet/leaderboard`.

## Known limitations

- `userFillsByTime` returns at most ~2,000 fills per call: chunks
  are subdivided on hitting the cap (this run: see
  backtest_results.json fetch log). The 25-minute fetch timebox
  may leave tail leaderboard wallets unattempted — recorded as
  `not_attempted`, never as zero-fill failures.
- The gross-volume anchor fixes order-splitting fragility, but a
  high-volume churner can still pass the DD gate on sheer volume
  (its slide is small relative to flow); the markout + hold gates
  do the work there.
- Max drawdown is fills-only (open positions not marked to
  market), so it is a lower bound on the true drawdown.
- Only BTC/ETH/HYPE round trips are copied: the fill-touch rule
  needs 1h bars and the local cache covers only those three coins.
  Other-coin round trips are excluded and counted, not missed.
- Markouts use candle closes, not mids — a 1m candle cannot
  resolve a 10s markout, so no 10s number is ever reported.
- Exit-missed trades (entry filled, exit leg missed) are marked at
  the window-end 1h close — a valuation, not a trade; no exit fee
  is charged on the mark, and the MTM is reported separately from
  realized net.
