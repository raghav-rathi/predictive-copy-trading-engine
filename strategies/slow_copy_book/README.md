# Slow-copy paper book (batch 57, ledger experiment #3)

Copy only slow, skilled leaders — as a maker — and log the follower
gap itself as the primary metric.

## Why

The ledger's research review (2026-12-06, repo-root `AGENTS.md`):
~97% of lead traders are profitable on their own accounts but only
~44% of their followers profit. The gap is delay, slippage caps
cancelling runaway winners, and double taker fees. The existing
forward copy book diagnosed the same failure in itself: it ranked
targets by leaderboard-style PnL and copied without markout or
hold-time gates. This experiment is the fix: screen leaders hard,
copy only the slow ones, execute as a maker (ALO), mirror exits
exactly, and measure how much of the leader's edge survives.

## Mechanism

1. **Screen** 15 public Hyperliquid vaults (see
   `~/workspace/copy-trading/paper_targets.json`) over 2026-11-16
   14:00 → 2026-12-06 14:00 UTC, two adjacent 10-day windows.
   A wallet is copy-eligible iff ALL of:
   - notional-weighted signed markouts at 60s AND 10min > 0
     (Zhai markout definition, 1m candles);
   - max drawdown of the cumulative net-PnL curve < 30%;
   - median hold >= 4h (FIFO-paired round trips);
   - >= 50 trades in the lookback;
   - no single coin > 80% of notional volume.
   See `eligibility.py` and `CALIBRATION.md`.
2. **Copy** each eligible wallet's completed round trips on
   BTC/ETH/HYPE only (the local 1h candle cache), at a fixed
   $1,000 notional per copied trade. Entries are ALO at the
   leader's fill price or better: the trade fills iff the NEXT 1h
   bar's range touches the leader price, subject to a 0.1%
   slippage cap on the bar's open. Exits mirror the leader's exit
   fill exactly, same rule. A missed leg costs nothing but counts
   in the gap. See `book.py`.
3. **Ledger** (`gap_ledger.py`): per copied trade, leader gross
   edge (leader exit − leader entry, signed, on $1,000 notional)
   vs follower realized net (follower exit − follower entry −
   maker fees). Missed-entry trades record follower net $0 with
   the leader edge intact — they widen the gap by the full edge.

## Gate

PASS iff median gap < 25% of the leader's per-trade gross edge
over >= 100 copied trades AND the book is net-positive after
fees. Fewer than 100 copied trades is INCONCLUSIVE (sample too
small to judge). Zero eligible wallets is an eligibility-gate
outcome, not a win/loss.

## Files

| File | Role |
|---|---|
| `eligibility.py` | Wallet screening, markouts, FIFO pairing, drawdown |
| `book.py` | Copy simulation: ALO fill rule, slippage cap, $1,000 sizing |
| `gap_ledger.py` | Per-trade gap ledger, summary, gate verdict |
| `run_backtest.py` | Live-fetch runner (only module that hits the network) |
| `test_slow_copy_book.py` | 37 unit tests, no network (all HTTP mocked) |
| `README.md` | This file |
| `BACKTEST.md` | Real numbers from the run |
| `CALIBRATION.md` | Every threshold + why |

## Usage

From the repo root:

    python3 strategies/slow_copy_book/run_backtest.py

Tests (offline):

    python3 -m unittest discover -s strategies/slow_copy_book -t .

## Sources

- Repo ledger: `AGENTS.md` — research review 2026-12-06, "Next
  experiments" #3; copy paper book diagnosis.
- Zhai, "Public Trader Identity: Adverse Selection and Return
  Predictability" (Baruch, Aug 2026),
  https://arxiv.org/pdf/2608.04373v2.pdf — markout definitions
  and the persistence result (Spearman ρ ≈ 0.52 across adjacent
  10-day windows; top wallets ~+3.1bp markouts).
- Hyperliquid public REST: `userFills` (2,000-fill cap),
  `candleSnapshot` (1m candles for markouts, 5,000 bars/call).

## Known limitations

- `userFills` returns at most the 2,000 most recent fills: wallets
  above the cap have truncated early-window coverage (flagged per
  wallet in the run output).
- Max drawdown is fills-only (open positions not marked to market),
  so it is a lower bound on the true drawdown.
- Only BTC/ETH/HYPE round trips are copied: the fill-touch rule
  needs 1h bars and the local cache covers only those three coins.
  Other-coin round trips are excluded and counted, not missed.
- Markouts use 1m candle closes, not mids — a 1m candle cannot
  resolve a 10s markout, so no 10s number is ever reported.
- Exit-missed trades (entry filled, exit leg missed) are marked at
  the window-end 1h close — a valuation, not a trade; no exit fee
  is charged on the mark.
