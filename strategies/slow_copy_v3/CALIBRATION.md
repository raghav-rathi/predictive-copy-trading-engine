# Calibration — slow_copy_v3 (batch 59)

Every threshold below was fixed **before** this run's live fetch and
is NOT tuned to this run's PnL. Where a number looks arbitrary, the
reasoning that picked it is stated so a later batch can challenge
it on the merits.

## The new drawdown anchor (the v3 advance)

**Gate:** `max_dd_usd <= 0.02 * gross_volume_usd`, where

- `max_dd_usd` = worst peak-to-trough slide of the cumulative
  net-PnL curve over realized closes (fills-only, open positions
  not marked — a lower bound on the true drawdown, as in v1/v2);
- `gross_volume_usd` = sum of `|px * sz|` over every fill in the
  30-day window.

### Why gross volume, and why it is not order-splitting-fragile

Batch 58's v2 gate anchored on the wallet's **median fill
notional** (`DD <= 5x median fill`). It failed 11 of 13 active
wallets, including all five markout-positive ones, and the v2
report diagnosed why: the median fill conflates order-splitting
with trade size. A wallet that splits one $10k order into 100
$100 fills has a median fill of $100, so a $500 drawdown reads as
5x — the same wallet trading whole reads 0.05x. The gate measured
execution style, not risk.

Gross volume is invariant to splitting by construction: splitting
an order changes the fill count and the median fill but not the
total dollars traded. `DD / gross volume` is the wallet's worst
slide **per dollar traded** — the capital a follower must reserve
per dollar of copied flow. It is a structural scale: independent
of PnL sign, trade count, and fill granularity. The unit test
`test_gross_volume_invariant_to_order_splitting` pins this
property, and `test_v3_passes_where_v2_anchor_fails` pins the
motivating case (600 tiny $10 fills: DD $60 is 1% of $6,000 volume
— v3 PASS — but 6x the $10 median fill — v2 FAIL).

### Why 2%

The threshold was chosen from the cost floor, not from the data:

- Maker round-trip cost is 3bp (0.03% of volume). 2% of volume is
  ~67 round trips' worth of fees per dollar traded — generous
  headroom over the cost floor: a wallet may slide 67x its fee
  budget in one drawdown and still pass.
- At the same time it binds: a wallet whose worst 30-day slide
  consumes more than 2 cents of every dollar it traded is
  churning through drawdowns comparable to its entire fee budget
  many times over — not a stability profile worth copying slowly.
- It is a ratio, not an absolute dollar cap, so a vault trading
  $100k fills is not judged against a wallet trading $500 fills.

The v2 diagnostic (`dd_ratio_median_trades`) is still reported
per wallet so the two anchors can be compared trade-for-trade,
but it gates nothing in v3.

### Rejected alternative: k x median daily |net PnL|

Median daily net-PnL magnitude is also splitting-invariant, but
it was rejected on structural grounds:

1. **Noisy for sparse traders.** A wallet active on 4 of 30 days
   has a median over 4 observations; one quiet day halves the
   allowance.
2. **Perversely lenient for consistent losers.** A wallet losing
   steadily every day has large daily |PnL|, inflating its own
   allowance — the gate would be loosest exactly where it should
   be tightest.
3. **Conflates win rate with size.** Daily |PnL| mixes how often
   the wallet wins with how big it trades; gross volume is a pure
   scale measure.

## Other thresholds (unchanged from v2 unless noted)

| Threshold | Value | Why |
|---|---|---|
| Min fills | 50 | A screen needs a sample; below this, hold/markout/DD are noise |
| Min realized closes | 10 | Median hold is meaningless without closes |
| Median hold | >= 4h | Ledger evidence: copying sub-1h holds loses to delay + fees; 4h is the slow-copy bar |
| Max coin share | 80% of volume | A one-coin wallet is a coin bet, not a trader to copy |
| Ranking markouts (batch-58 W2) | 600s > 0 AND 3600s > 0 | **New in v3.** The follower holds >= 4h, so an edge that has decayed to negative by 1h is not an edge the follower can capture. Batch 58's 3600s persistence was weak (Spearman -0.136, FAIL), so this is a stricter skill test, not a persistence claim |
| Fresh 10min markout | > 0 when >= 20 fills measurable on the 5m grid | Recency check on this run's own fills; 5m retention (~17d) covers only the window tail, so fewer measurable fills means "not measurable", not a fail |
| Fresh 60s markout | diagnostic only | 1m retention (~3.5d) cannot gate a 30-day window |
| Copy size | $1,000/trade | Fixed notional keeps the gap metric clean across wallets of wildly different size |
| ALO slippage cap | 0.1% on next-bar open | Maker discipline: never chase a runaway entry |
| Maker fee | 0.015%/leg | Hyperliquid base maker tier |
| Gate: median gap | < 25% of median leader edge, >= 100 trades | The ledger's experiment #3 gate, unchanged |
| Gate: book net | realized > 0 after fees | Unrealized MTM never counts (batch-57 lesson) |

## Known limitations

- Ranking input (batch-58 W2, Nov 27–Dec 7) overlaps the copy
  window's last 10 days — the ranking is in-sample for the tail.
  The fresh-10min recency check (measured on this run's own
  fills) is the only out-of-sample-ish guard. A fully
  out-of-sample ranking would need a fresh markout run over a
  disjoint window.
- The 95-wallet universe is rebuilt live from the leaderboard
  file; if the file changed since batch 58, membership and ranks
  shift. Ranking lookup matches on the address prefix embedded in
  the label, not the rank number, so re-ranked wallets still find
  their batch-58 row.
- Max drawdown is fills-only (open positions not marked), so it
  is a lower bound on the true drawdown.
- Only BTC/ETH/HYPE round trips are copied: the fill-touch rule
  needs 1h bars and the local cache covers only those three coins.
- Markouts use candle closes, not mids; 1m candles cannot resolve
  a 10s markout, so no 10s number is ever reported.
- `userFillsByTime` returns at most ~2,000 fills per call: chunks
  are subdivided on hitting the cap. The 25-minute fetch timebox
  may leave tail leaderboard wallets unattempted; they are
  recorded as `not_attempted`, never as zero-fill failures.
