# Calibration — slow_copy_book

Every threshold, what it is, and why. No parameter was tuned to
PnL: thresholds come from the ledger's research review and the
experiment spec, fixed before the run.

## Windows

- Full lookback / simulation: 2026-11-16 14:00 → 2026-12-06 14:00
  UTC, ms `[1794837600000, 1796565600000)`.
- W1: `[1794837600000, 1795701600000)` (Nov 16 14:00 → Nov 26
  14:00 UTC). W2: `[1795701600000, 1796565600000)`.
- Constants re-derived with `date -d` for this run. Warning: the
  sibling `markout_scorer` strategy (same batch) carries window
  constants that land on 2026-10-24 → 2026-11-13 despite its
  comments — do NOT copy them. Its window is wrong; ours is
  verified.

## Eligibility gates (all must pass)

| Gate | Value | Why |
|---|---|---|
| 60s markout (notional-weighted) | > 0 bp | Zhai: signed markout is the adverse-selection / skill measure. A wallet whose fills are systematically followed by adverse moves is not skilled, whatever its PnL says. |
| 10min markout (notional-weighted) | > 0 bp | Same at the horizon a slow copier can actually react to. Both horizons must clear — a 60s-only positive can be microstructure noise. |
| Markout coverage | >= 50% of fill notional | Below half coverage the markout is not evidence about the wallet. Fills on coins whose 1m candles failed to fetch are excluded per horizon. |
| Max drawdown | < 30% | Ledger spec. Computed on the cumulative net-PnL curve (Σ `closedPnl − fee` per close, time-ordered). If the curve never goes positive, DD is undefined and the gate fails. Fills-only: open positions are not marked, so this is a lower bound. |
| Median hold | >= 4h | Ledger evidence: copying wallets with median hold < 1h is uncopyable from this machine; >= ~4h is the spec's slow-copy bar. Median across close fills (each close = one size-weighted hold). |
| Realized closes | >= 10 | A median hold over fewer than 10 closes is noise. Not a ledger gate — a statistical floor for the hold gate. |
| Trades in lookback | >= 50 fills | Ledger spec. A fill is one execution (open or close). |
| Top-coin volume share | <= 80% | Ledger spec. A wallet that is really a single-coin bet is not a diversified leader; its markouts would be one coin's regime. |

## Markout definition

Signed markout at horizon Δ (bp), per fill:

    markout = side_sign * (close(t + Δ) - px) / px * 10_000

- `side_sign` = +1 for a buy (Open Long / Close Short), −1 for a
  sell (Open Short / Close Long); falls back to Hyperliquid
  `side` ("B" = buy, "A" = sell) when `dir` is unreadable.
- `close(t + Δ)` = close of the 1m candle containing t + Δ
  (fetched live via `candleSnapshot`, chunked at 5,000 bars).
- Reported per horizon as the notional-weighted mean across all
  fills in the window (opens and closes — a close fill's markout
  measures whether the exit was well timed).
- No 10s markout is reported: public REST 1m candles cannot
  resolve it.

## FIFO pairing approximation

Hyperliquid fills carry no position id, so closes are paired to
opens oldest-first per coin per wallet (same as the repo scorer's
FIFO profiler). Consequences:

- A wallet that flips a coin long→short without an intervening
  close, or holds several same-coin lots, pairs oldest-first.
  Holds and round-trip entry prices are therefore approximations
  when a wallet runs overlapping same-coin positions.
- A close with no matching in-window open lot (entry predates the
  lookback) is skipped: its round trip cannot be copied and it
  contributes no hold. Its `closedPnl` still counts in the
  cumulative-PnL / drawdown curve (that curve is per close fill,
  not per round trip).
- Each matched lot portion is one copied trade (a close matching
  three lots = three copied trades, each $1,000 notional).

## Fill rule (book.py)

- **Next bar**: first local 1h bar with start strictly after the
  leader's fill time. A fill in the last cached hour has no next
  bar → miss (`no-bar`).
- **Slippage cap (checked first)**: buy leg missed if the bar's
  open > leader px × 1.001; sell leg missed if open < leader px ×
  0.999. Rationale: if the market has already run > 0.1% past the
  leader's price by the next bar's open, the ALO at the leader
  price is stale — the runaway winner the ledger warns about.
  A 1e-9 relative epsilon keeps an open *exactly* 0.1% away from
  tripping on float noise.
- **Touch rule**: buy fills iff bar low <= leader px; sell fills
  iff bar high >= leader px. A filled leg executes at the leader
  price (no price improvement credited — conservative).
- **Exits**: same rule applied to the leader's exit fill, opposite
  direction. Exit-missed trades are marked at the window-end 1h
  close (last local bar at or before 2026-12-06 14:00 UTC) and
  flagged; the mark is a valuation, not a trade, so no exit fee.

## Sizing and costs

- Fixed **$1,000 notional per copied trade**. Leader sizes vary
  hugely (a vault's $500k BTC fill and its $200 HYPE fill are not
  comparable positions); fixed size keeps the gap metric clean —
  every copied trade contributes one comparable leader-edge vs
  follower-net pair. It also means book PnL is a per-trade
  average scaled by count, not a capital-deployment result.
- **Maker fee 0.00015 per filled leg** on the $1,000 notional
  ($0.15/leg, $0.30/round trip). Hyperliquid base maker tier.
  Missed legs pay no fee. No taker fees anywhere in this book.
- **No funding, no leverage, no slippage beyond the cap**: the
  book measures the follower gap, not a deployable P&L. Funding
  over multi-hour holds is a second-order term at these sizes
  and is out of scope for this experiment.

## Gap-ledger definition

Per copied trade (all on $1,000 notional):

    leader_edge  = side * (exit_px - entry_px) / entry_px * 1000
    follower_net = side * (f_exit - f_entry) / f_entry * 1000 - fees
    gap          = leader_edge - follower_net

- Entry-missed: follower net = $0, fees $0, gap = full leader edge.
- Exit-missed: follower exit = window-end close, one leg of fees.
- Summary medians are over ALL copied trades (missed included —
  misses ARE the gap); filled-only median gap is reported for
  diagnosis.
- Gate: median gap < 25% of the median leader edge per trade, over
  >= 100 copied trades, book net-positive after fees. If the
  median leader edge is <= 0 there is no edge to preserve and the
  gate fails.

## Fetch notes

- `userFills` returns at most the 2,000 most recent fills per
  wallet. A wallet above the cap has truncated early-window
  coverage; the run flags it and reports the earliest fill seen.
- Polite fetching: ~0.5s between calls, up to 3 attempts on
  429 / 5xx / RemoteDisconnected with exponential backoff, then
  the failure is recorded and the run continues with the wallets
  that did fetch.
- Live-fetch phase timeboxed at ~25 min; if the deadline hits
  during 1m-candle fetching, remaining coins are skipped and
  reported as candle failures (their fills lose markout coverage).
- Local candle cache `data/candles/{BTC,ETH,HYPE}_1h.csv` is the
  fill-touch source; its last bar is 2026-12-06 13:00 UTC.
