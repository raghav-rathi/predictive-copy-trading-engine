# Markout Scorer — Calibration

## Windows

Two adjacent 10-day windows ending 2026-12-06 14:00 UTC:

| Window | Start (UTC) | End (UTC) | Start ms | End ms |
|---|---|---|---|---|
| W1 | 2026-11-16 14:00 | 2026-11-26 14:00 | 1794837600000 | 1795701600000 |
| W2 | 2026-11-26 14:00 | 2026-12-06 14:00 | 1795701600000 | 1796565600000 |

Ms constants verified against `date -d` (UTC) and pinned by a
unit test. Fills are filtered client-side: `start_ms <= time <
end_ms`.

## Markout horizons and price grids

| Horizon | Price source | Markout price definition |
|---|---|---|
| 60s | 1m candles | close of the 1m candle containing t + 60s |
| 10min | 5m candles | close of the 5m candle containing t + 600s |
| 15min | 15m candles | close of the 15m candle containing t + 900s |

The price is the candle *close*, i.e. the price at the end of
the bucket containing t + Δ — the same convention at every
grid. A fill contributes to a horizon only when a candle covers
t + Δ; coverage counts (`n`) are reported with every number.

## The 10-second limitation

Zhai's headline horizon is 10s. Public REST cannot resolve it:
the finest public price grid is 1m candles. `markout_10s()` in
`markout.py` is implemented against an explicit mid-price
*series* parameter (e.g. from a WebSocket trade feed) so the
horizon is implemented and tested — but this package never feeds
it candle data and reports no 10s number from live data.

## Candle retention (probed 2026-12-06)

`candleSnapshot` serves only the most recent ~5,000 candles per
interval; older ranges return `[]`, not an error:

| Interval | Retention | Reach on 2026-12-06 |
|---|---|---|
| 1m | ~5,000 min ≈ 3.5 days | back to ~2026-12-03 |
| 5m | ~25,000 min ≈ 17 days | back to ~2026-11-19 |
| 15m | ~75,000 min ≈ 52 days | full window (from 2026-11-16) |

`CandleCache` fetches per coin in chunks of at most 4,900
candles (safety margin under the ~5,000 cap) and clamps the
fetch range to the servable window, so no calls are wasted on
ranges the endpoint cannot serve. A failed coin fetch is
recorded in `fetch_errors` and surfaces in `results.json`;
it is never silently retried into a stale price, and a missing
candle (gap) yields `None`, never the previous candle's close.

## Minimum-fill thresholds

- A wallet qualifies for the persistence test only with
  **≥ 10 fills in EACH window** and a computable markout at
  that horizon in both windows.
- The gate needs **≥ 8 qualifying wallets**; fewer is
  INCONCLUSIVE (ρ and n still reported, no pass/fail claimed).
- Gate: **Spearman ρ > 0.3** at the 60s horizon.

## `userFills` 2,000-fill cap

The API returns at most the 2,000 most recent fills per wallet.
`fetch_wallet_fills` flags `truncated` when the response hits
the cap AND the earliest fill is after W1 start. Truncated
wallets' W1 fill counts are lower bounds; fills before the
earliest returned fill are unknowable from this endpoint. In
the 2026-12-06 run: AIQuantPulse, songer1993.hl, pakhom.

## Fee / PnL / drawdown approximations

- **Net PnL** per wallet per window = Σ (`closedPnl` − `fee`)
  over fills in the window, straight from Hyperliquid fill
  fields. `closedPnl` is 0 on opens, so opens contribute only
  their fee. No funding payments are modelled (fills carry no
  funding field).
- **Max drawdown** = worst peak-to-trough decline of the
  cumulative net-PnL curve ordered by fill time. Fills-only:
  open positions are NOT marked to market — they contribute
  nothing until closed. Treat the reported DD as a lower bound
  on the true drawdown, and note that a wallet whose cumulative
  curve never rises (e.g. Black Ops, Ultron in this run) reports
  max DD = |net PnL| by construction.
- **No parameter tuning to PnL.** Windows, horizons, and
  thresholds were fixed before the run; nothing was adjusted
  after seeing the numbers. The 15min horizon was added as a
  robustness check only after the 1m-retention limit was
  measured, and it is reported as such — it does not replace
  the 60s gate.

## Fetch politeness

~0.5s between API calls; up to 3 attempts on 429 / 5xx /
connection drops with exponential backoff (2s, 4s), then the
failure is recorded and the run continues. Live-fetch timebox
25 minutes (`--timebox-minutes`); the 2026-12-06 run took
~250s.
