# BACKTEST — forward_paper_v2 (OOS day 2)

## Window

Out-of-sample slice: **2026-12-07T14:00:00Z -> 2026-12-09T13:00:00Z**
(last bar). This run processed the day-2 bars only:
**2026-12-08 14:00 UTC -> 2026-12-09 13:00 UTC** (24 bars per
book, 144 total). The OOS clock started Dec 7; day 1 (Dec 7
14:00 -> Dec 8 13:00) was run by batch 59 under v1. Candle
cache: `data/candles/{BTC,ETH,HYPE}_1h.csv`, extended to the
window (BTC/ETH 6,472 bars, HYPE 6,470; last bar 13:00 UTC
Dec 9).

## Cost model

Maker with adverse-selection haircut: **9bp round trip**
(0.015% maker fee + 0.03% haircut per side). Sizing $10k per
(strategy, coin) book, same as v1 and the graduation rule.
Fill model: strict trade-through ALO (see CALIBRATION.md) —
the only change from v1.

## Results — OOS total (Dec 7 14:00 -> Dec 9 13:00)

| strategy | trades | win% | net | gross | fees | PF | expectancy |
|----------|--------|------|-----|-------|------|----|------------|
| day_of_week_effect | 0 | — | $0.00 | $0.00 | $0.00 | — | — |
| hammer | 1 | 0.0% | −$125.72 | −$122.68 | $3.04 | 0.00 | −$125.72 |
| **combined** | **1** | **0.0%** | **−$125.72** | **−$122.68** | **$3.04** | **0.00** | **−$125.72** |

Sharpe / max DD are 0.0 on a single-trade book (no meaningful
curve yet). Per-book equity at Dec 9 13:00: all books $10,000
except hammer|HYPE at $9,874.28.

## The one fill

hammer HYPE long, entered Dec 8 12:00 at $59.993 (v1 fill,
carried over in the seed), qty 57.4052, stop $58.251:

* Dec 8 15:00 bar: low $57.842 ≤ stop → stop exit requested,
  limit posted at the 15:00 close, $57.856.
* Dec 8 16:00 bar: low $57.725 < $57.856 → strict
  trade-through, filled at $57.856. Bars held 4.
* Gross −$122.68, fees $3.04, **net −$125.72**.

No new entries were posted on day 2 in any book; **0 open
positions** at the close of the run. HYPE then rallied to
$63.85 by Dec 9 13:00 — the stop did its job of cutting the
position before the dip, and the rally after the exit is not
recoverable paper PnL; that is what a stop is.

## Latency / clock (measured 2026-12-09 ~14:34 UTC)

| measurement | median | samples |
|-------------|--------|---------|
| WS allMids subscribe → first message | 264ms | 250 / 264 / 304ms |
| WS BTC trades subscribe → first trade msg | 302ms | 295 / 302 / 350ms |
| REST RTT (`meta` POST) | 932ms* | 743 / 932 / 1,013ms (3 of 8 attempts succeeded) |
| VM clock lag vs Hyperliquid server | ~0.8s | 0.44 / 0.79 / 1.23s |

\*REST RTT is inflated by the egress proxy and the endpoint's
current flakiness (IncompleteRead ×4, HTTP 429 ×1 across 8
attempts); batch 57's 437–480ms was measured differently.
The WS numbers are the ones that matter for order flow, and
they are in the same ballpark as batch 59 (106–257ms).

## Verdict — graduation HOLDS

OOS day 2 closed the book's only open position as a stop loss
(−$125.72). One trade is noise, not evidence for or against
the edge; the graduation was granted on the selection-window
numbers under the haircut model, and nothing in day 2
falsifies it. The book stays live with 0 open positions. The
strict fill rule changed nothing on day 2 (the exit filled on
a genuine trade-through, not a touch) — the tightening is
conservative insurance for future fills, not a result-changer
today.
