# Calibration — slow_copy_v2

Every threshold, what it is, and why. The dollar-drawdown gate
and the markout-ranking input are new in v2; the rest is unchanged
from batch 57 and is restated here so this file stands alone.

## Windows

- Full lookback / simulation: 2026-11-07 14:00 → 2026-12-07 14:00
  UTC, ms `[1794060000000, 1796652000000)`.
- W1: `[1794060000000, 1795356000000)` (Nov 7 14:00 → Nov 22
  14:00 UTC). W2: `[1795356000000, 1796652000000)`.
- Constants re-derived with `date -d` for this run (Sat Nov 7 /
  Sun Nov 22 / Mon Dec 7, 14:00 UTC).

## The dollar-drawdown gate (new in v2)

### Definition

Let the cumulative net-PnL curve be Σ (`closedPnl − fee`) over a
wallet's close fills, time-ordered, starting at $0. The **dollar
drawdown** is the worst peak-to-trough decline of that curve in
dollars:

    max_dd_usd = max over t of (peak_so_far(t) − cum(t)), peak from $0

The gate is:

    max_dd_usd <= 5 × median_fill_notional

where `median_fill_notional` is the median |px × sz| over the
wallet's fills in the window. The threshold is therefore stated in
dollars per wallet (5× its own median fill), not as an absolute
dollar cap — a vault trading $100k fills is not judged against a
wallet trading $500 fills. The gate measures stability relative to
the wallet's own trade size: a leader that gives back more than
five of its own typical trades in one slide is not stable enough
to copy at $1,000/trade.

### Why the % version failed (batch 57)

Batch 57 measured max DD as a percentage of the peak cumulative
PnL: `(peak − trough) / peak`. When the peak cumulative PnL is
small — tens of dollars — a modest dollar loss reads as thousands
of percent: Apex 5,316.7%, pakhom 4,377.2%, winning-fortunes
3,793.4%, Aaroh 1,607.0%. The percentage is dominated by the
denominator (how lucky the wallet's best streak was), not by the
size of the slide. It also has no defined value when the curve
never goes positive (Black Ops, Ultron in batch 57: cum PnL
−$219,832 / −$116,776). The dollar version is always defined
(peak starts at $0, so a never-positive curve's DD is its lowest
point) and measures the slide itself.

### Known weakness of the median-fill anchor (found in this run)

The median fill notional is dragged down when a wallet splits
orders into many dust-size fills: songer1993.hl and pakhom have
median fills of $31.01 / $31.72 over thousands of fills, so
$1,817 / $14,896 drawdowns read as 58.6× / 469.6×. The anchor
measures order-splitting, not trade size. This run does NOT
re-tune the threshold (it was fixed before the run); a future
revision should anchor on median **round-trip** notional or mean
fill notional and report both. See BACKTEST.md Finding 2.

## Eligibility gates (all must pass)

| Gate | Value | Why |
|---|---|---|
| Batch-57 W2 60s markout | > 0 bp | Ranking input (`markout_scorer/results.json`, W2 Nov 26–Dec 6). 1m candles only reach back ~3.5 days, so a fresh 60s markout over a 30-day window is unmeasurable — the batch-57 value is the ranking. |
| Batch-57 W2 10min markout | > 0 bp | Same ranking input (5m candles in the scorer). Both horizons must clear — a 60s-only positive can be microstructure noise. |
| Fresh 10min markout (5m candles) | > 0 bp, when ≥ 20 fills measurable | Recency check on this run's own fills (Nov 20–Dec 7, the 5m retention window). If fewer than 20 fills are measurable the check is flagged "not measurable" and does not fail the wallet — inactivity in the retention window is a data gap, not a skill signal. |
| Fresh 60s markout (1m candles) | diagnostic only | 1m retention (~3.5 days, from ~Dec 4) is too short to gate a 30-day window. Reported with its measurable-fill count; never gates. |
| Dollar drawdown | ≤ 5× median fill notional | See above. Computed on the cumulative net-PnL curve (Σ `closedPnl − fee` per close, time-ordered). Fills-only: open positions are not marked, so this is a lower bound. If fewer than 10 realized closes exist, the gate fails (no curve to measure). |
| Median hold | ≥ 4h | Ledger evidence: copying wallets with median hold < 1h is uncopyable from this machine; ≥ ~4h is the spec's slow-copy bar. Median across close fills (each close = one size-weighted hold, FIFO-paired). |
| Realized closes | ≥ 10 | A median hold over fewer than 10 closes is noise. Not a ledger gate — a statistical floor for the hold gate. |
| Trades in lookback | ≥ 50 fills | Ledger spec. A fill is one execution (open or close). |
| Top-coin volume share | ≤ 80% | Ledger spec. A wallet that is really a single-coin bet is not a diversified leader; its markouts would be one coin's regime. |
| Markout coverage (fresh 10min) | reported, not gated | Fraction of window fill notional with a covering 5m price. Not gated: 5m retention starts ~Nov 20, so early-window activity is uncovered by construction — gating on it would punish early activity, a data artifact. |

## Markout definition

Signed markout at horizon Δ (bp), per fill — same as batch 57
and the scorer:

    markout = side_sign * (close(t + Δ) - px) / px * 10_000

- `side_sign` = +1 for a buy (Open Long / Close Short), −1 for
  a sell (Open Short / Close Long); falls back to Hyperliquid
  `side` ("B" = buy, "A" = sell) when `dir` is unreadable.
- `close(t + Δ)` = close of the candle containing t + Δ: the 1m
  candle for 60s, the 5m candle for 10min (the scorer's price
  grids; 5m retention ~17 days reaches Nov 20, 1m ~3.5 days
  reaches Dec 4).
- Reported per horizon as the notional-weighted mean across fills.
- No 10s markout is reported: public REST 1m candles cannot
  resolve it.

## FIFO pairing approximation

Unchanged from batch 57: Hyperliquid fills carry no position id,
so closes are paired to opens oldest-first per coin per wallet.
A close with no matching in-window open lot (entry predates the
lookback) is skipped. Each matched lot portion is one copied
trade (a close matching three lots = three copied trades, each
$1,000 notional).

## Fill rule (book.py — unchanged from batch 57)

- **Next bar**: first local 1h bar with start strictly after the
  leader's fill time. A fill in the last cached hour has no next
  bar → miss (`no-bar`).
- **Slippage cap (checked first)**: buy leg missed if the bar's
  open > leader px × 1.001; sell leg missed if open < leader px ×
  0.999. A 1e-9 relative epsilon keeps an open *exactly* 0.1% away
  from tripping on float noise.
- **Touch rule**: buy fills iff bar low <= leader px; sell fills
  iff bar high >= leader px. A filled leg executes at the leader
  price (no price improvement credited — conservative).
- **Exits**: same rule applied to the leader's exit fill, opposite
  direction. Exit-missed trades are marked at the window-end 1h
  close (last local bar at or before 2026-12-07 14:00 UTC) and
  flagged; the mark is a valuation, not a trade, so no exit fee.

## Sizing and costs

- Fixed **$1,000 notional per copied trade** (same as batch 57).
- **Maker fee 0.00015 per filled leg** on the $1,000 notional
  ($0.15/leg, $0.30/round trip). Missed legs pay no fee.
- **No funding, no leverage, no slippage beyond the cap**: the
  book measures the follower gap, not a deployable P&L.

## Gap-ledger definition (v2 — realized/unrealized split)

Per copied trade (all on $1,000 notional):

    leader_edge  = side * (exit_px - entry_px) / entry_px * 1000
    follower_net = side * (f_exit - f_entry) / f_entry * 1000 - fees

- **Realized net** = filled trades' follower net, plus
  exit-missed trades' entry-leg fee only (−$0.15: the entry leg
  traded, the exit has not — the MTM move on the open lot is not
  cash). Entry-missed trades contribute $0.
- **Unrealized MTM** = exit-missed trades' gross MTM move
  (`follower_net_usd + fees_usd` — the fee stripped back out).
  Filled and entry-missed trades contribute $0.
- Invariant: realized + unrealized == the blended book net
  (reported as `book_net_blended_usd` and never quoted as profit).
- Gate: median gap < 25% of the median leader edge per trade
  (all-trades median, batch-57 definition — misses included),
  over ≥ 100 copied trades, **and realized net > 0**. Unrealized
  MTM never counts toward the net-positive test.

## Fetch notes

- `userFillsByTime` (time-paged, 10-day chunks, subdivided when a
  chunk hits the ~2,000-fill cap, deduplicated by `tid`) replaces
  batch 57's `userFills`. This run: 27,808 fills, 0 errors, no
  truncated chunks — full 30-day coverage for every wallet.
  If `userFillsByTime` fails for a wallet, the runner falls back
  once to `userFills` and flags it (no wallet needed it).
- 1m candles servable from ~2026-12-04 04:44 UTC, 5m from
  ~2026-11-20 14:04 UTC at run time (the endpoint serves only the
  most recent ~5,000 candles per interval). Ranges older than that
  are not requested.
- Polite fetching: the scorer's `api_post` (~0.5s between calls,
  up to 3 attempts on 429 / 5xx / drops). Live-fetch phase
  timeboxed at ~25 min (this run: 306 s).
- Local candle cache `data/candles/{BTC,ETH,HYPE}_1h.csv` is the
  fill-touch source; its last bar is 2026-12-07 13:00 UTC.
