# Slow-copy paper book v2 (batch 58, ledger experiment #3)

Copy only slow, skilled leaders — as a maker — and log the follower
gap itself as the primary metric.

## Why

Batch 57's `slow_copy_book` was INCONCLUSIVE: 1/15 wallets
eligible, 78 copied trades (< 100 gate), only 5 filled, and the
max-drawdown-% gate proved fragile — peaks of tens of dollars
produced DD readings of 1,607–5,316%. This version advances ledger
experiment #3 with three changes: a **dollar drawdown gate** in
place of the % gate, a **30-day window** (2026-11-07 → 2026-12-07
UTC), and **time-paged `userFillsByTime`** fills instead of the
2,000-most-recent `userFills` cap that truncated batch 57's
early-window coverage.

## Mechanism

1. **Screen** 15 public Hyperliquid vaults (see
   `strategies/markout_universe/vault_targets.json`) over 2026-11-07
   14:00 → 2026-12-07 14:00 UTC, two 15-day halves. A wallet is
   copy-eligible iff ALL of:
   - batch-57 W2 markout ranking positive at 60s AND 10min
     (`markout_scorer/results.json` — 1m retention makes a fresh
     60s markout unmeasurable over 30 days);
   - fresh 10min markout (5m candles, Nov 20–Dec 7) > 0, when
     ≥ 20 fills are measurable;
   - **dollar drawdown ≤ 5× the wallet's median fill notional**
     (worst peak-to-trough slide of the cumulative net-PnL curve,
     in dollars — see CALIBRATION.md for the definition and why
     the % version failed);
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
   in the gap. Mechanics unchanged from batch 57 — `book.py`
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

## Verdict: INCONCLUSIVE (0/15 eligible, 0 copied trades)

**Run 2026-12-07 ~14:20 UTC — 0 eligible wallets, 0 copied
trades, realized net $0.00, unrealized MTM $0.00.** The dollar-DD
gate (5× median fill) is now the binding screen: it fails 11 of
13 active wallets, including all five markout-positive ones
(Aaroh 13.1×, GeorgV 8.3×, AIQuantPulse 430.0×, V3 momentum
10.5×, Apex 13.8×). Only Queen (2.1×) and Aquila (1.9×) pass
the DD gate, and both fail on markouts. Two honest caveats: the
median-fill anchor is fragile to order-splitting (songer/pakhom
median fills are $31, so modest drawdowns read as 58×/470×),
and the 30-day universe is mostly losing money (only GeorgV
+$10,386 and Queen +$234 net-positive). The fresh 10min
re-measurement validates the ranking input (sign agreement
13/13 wallets), so the screen's failure is a DD-gate problem,
not a markout-data problem. Full numbers in BACKTEST.md.

## Files

| File | Role |
|---|---|
| `eligibility.py` | Wallet screening: batch-57 ranking input, fresh markouts, dollar-DD gate, hold/count/concentration |
| `book.py` | Copy simulation — re-export of `slow_copy_book.book` (mechanics unchanged from batch 57) |
| `gap_ledger.py` | Per-trade gap ledger with the realized/unrealized split and the realized-basis gate |
| `run_backtest.py` | Live-fetch runner (only module that hits the network): `userFillsByTime` paging + 5m/1m candle caches |
| `test_slow_copy_v2.py` | 31 unit tests, no network (all HTTP mocked) |
| `backtest_results.json` | Full eligibility table, fetch metadata, ledgers, gate verdict |
| `README.md` | This file |
| `BACKTEST.md` | Real numbers from the run |
| `CALIBRATION.md` | Every threshold + why |

## Usage

From the repo root:

    python3 strategies/slow_copy_v2/run_backtest.py

Tests (offline):

    python3 -m unittest discover -s strategies/slow_copy_v2 -t .

## Sources

- Repo ledger: `AGENTS.md` — research review 2026-12-06, "Next
  experiments" #3; batch-57 `slow_copy_book` record.
- Batch-57 markout ranking:
  `strategies/markout_scorer/results.json` (W2, Nov 26–Dec 6).
- Zhai, "Public Trader Identity: Adverse Selection and Return
  Predictability" (Baruch, Aug 2026),
  https://arxiv.org/pdf/2608.04373v2.pdf — markout definitions
  and the persistence result.
- Hyperliquid public REST: `userFillsByTime` (time-paged),
  `candleSnapshot` (5m/1m candles for markouts, ~5,000-bar
  retention per interval).

## Known limitations

- `userFillsByTime` returns at most ~2,000 fills per call: chunks
  are subdivided on hitting the cap (this run: no truncated
  chunks, full 30-day coverage for all 15 wallets).
- The median-fill anchor conflates order-splitting with trade
  size (see BACKTEST.md Finding 2); a future revision should
  anchor on median round-trip or mean fill notional.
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
