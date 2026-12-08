# Forward Graduation — Backtest & Replication

Window for the replication check: t in [1773525600000,
1796738400000) = 2026-03-14 22:00 UTC -> 2026-12-08 14:00 UTC
(exclusive). Bar counts: BTC 6,448, ETH 6,448, HYPE 6,446.
$10,000 start per coin, funding OFF. Cost model throughout:
maker-haircut, 9bp round trip (0.015% fee + 0.03% slippage
per side).

Two views of the same window, same cost model:

* **house** — the batch-57 methodology: house harness
  (`strategies/backtest.py`), next-bar-open execution, haircut
  costs. Like-for-like against batch 57's graduation numbers.
* **ALO** — this package's runner: limit orders at the signal
  bar's close, fill only when a later bar trades through the
  limit within 6 bars. The stricter, maker-realistic view.

Machine-readable numbers: `replication_results.json` (same
directory). Run:
`python3 strategies/forward_graduation/run_forward.py --replicate`.

## Replication — does batch 57's graduation still hold?

Batch 57 (window ending 2026-12-06 14:00 UTC): dow +$6,667.42
(225 trades, PF 1.62), hammer +$3,712.15 (119 trades, PF 1.59).

| Strategy | View | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|---|
| day_of_week_effect | house | 228 | 43.9% | +6,565.85 | +8,221.59 | 1,655.74 | 1.61 | 2.14 | −5.1% |
| day_of_week_effect | ALO | 227 | 48.5% | +6,919.48 | +8,588.05 | 1,668.57 | 1.63 | 2.19 | −4.6% |
| hammer | house | 119 | 42.0% | +3,712.15 | +4,607.76 | 895.61 | 1.59 | 1.91 | −3.9% |
| hammer | ALO | 114 | 44.7% | +3,712.96 | +4,581.17 | 868.22 | 1.58 | 1.90 | −5.1% |

**Verdict: graduation HOLDS, on both views.**

* dow, house method: +$6,565.85 vs batch 57's +$6,667.42
  (−$101.57). The two extra days added exactly one Monday
  long leg per coin (Dec 7): BTC −$20.16, ETH +$38.05,
  HYPE −$119.47. Three trades, net −$101.57 — the new leg lost
  money and the graduation margin barely moved.
* hammer, house method: +$3,712.15 — **identical to batch 57
  to the cent**. No hammer trade closed in the two-day
  extension (119 trades in both windows); the only new
  activity is a HYPE long opened Dec 8 12:00, still open at
  the window end.
* ALO vs house: dow +$6,919.48 vs +$6,565.85 (+$353.63);
  hammer +$3,712.96 vs +$3,712.15 (+$0.81). The stricter
  fill model does NOT kill the edge — on dow it improves it
  (limit fills at the signal close beat next-open fills; win
  rate 48.5% vs 43.9%). The ALO numbers are within noise of
  the house numbers on both strategies, which is the result
  that matters: graduation is not an artifact of assuming
  fills.

## Per-coin splits (extended window)

### day_of_week_effect

| Coin | View | Trades | Win% | Net $ | PF | Entries posted/filled/cancelled | Exits posted/filled/cancelled |
|---|---|---|---|---|---|---|---|
| BTC | house | 76 | — | +1,462.73 | 1.39 | — | — |
| BTC | ALO | 76 | — | +2,192.90 | 1.61 | 76 / 76 / 0 | 76 / 76 / 0 |
| ETH | house | 76 | — | +3,535.59 | 2.07 | — | — |
| ETH | ALO | 75 | — | +3,775.52 | 2.13 | 76 / 75 / 1 | 77 / 75 / 2 |
| HYPE | house | 76 | — | +1,567.52 | 1.41 | — | — |
| HYPE | ALO | 76 | — | +951.06 | 1.23 | 76 / 76 / 0 | 76 / 76 / 0 |

All three coins green under both views. ETH carries the book
in both. The only cancelled ALO entry in the whole window is
one dow ETH leg; the only cancelled exits are two dow ETH
exits (both re-posted and filled). ALO fill reliability on dow:
227 of 228 entries filled, 227 of 229 posted exits filled.

Note the HYPE divergence: ALO nets +$951 vs house +$1,567
on the same 76 trades. Limit fills are not uniformly better
per coin — the combined edge survives, the per-coin split
moves around. Do not over-read a single coin.

### hammer

| Coin | View | Trades | Win% | Net $ | PF | Entries posted/filled/cancelled | Exits posted/filled/cancelled |
|---|---|---|---|---|---|---|---|
| BTC | house | 37 | — | +254.66 | 1.12 | — | — |
| BTC | ALO | 36 | — | +425.71 | 1.20 | 36 / 36 / 0 | 36 / 36 / 0 |
| ETH | house | 41 | — | +2,695.32 | 2.20 | — | — |
| ETH | ALO | 40 | — | +2,115.90 | 1.88 | 40 / 40 / 0 | 40 / 40 / 0 |
| HYPE | house | 41 | — | +762.16 | 1.39 | — | — |
| HYPE | ALO | 38 | — | +1,171.35 | 1.64 | 39 / 39 / 0 | 38 / 38 / 0 |

ALO has 5 fewer closed trades than house (114 vs 119) with
essentially identical net (+$3,712.96 vs +$3,712.15). The
gap is timing, not cancelled entries (zero cancelled entries
on hammer): ALO entries fill 1+ bars later than the house
open, so positions desync — a signal that fires while the
ALO book is still holding a (later-filled) position is
skipped where the house book took it, and one HYPE long is
still open at the window end (entry $59.99, Dec 8 12:00 UTC,
1 bar held, MTM −$54.77 in the replication book). Fewer
trades, same money: the ALO runner is not cherry-picking.

## First out-of-sample day — 2026-12-08

OOS slice: bars from 2026-12-07 14:00 UTC onward (24 bars per
coin, last cached bar 2026-12-08 13:00 UTC), replayed by the
ALO runner into `paper_state.json`. Say it plainly: **24 bars
is not a sample.** Nothing below is evidence for or against
either strategy; it is the state file working, and the 4–8
week OOS clock starting today, 2026-12-08.

* Bars processed: 144 (24 bars x 6 books). Fills: 0.
  Combined net: $0.00.
* day_of_week_effect: 0 entries posted on any coin. No
  Sunday/Wednesday 23:00 signal falls in the slice, and the
  Monday 23:00 bar is a long-exit signal while the book starts
  flat — correctly, nothing happens.
* hammer: 1 entry posted and filled — HYPE long, entry
  $59.99, qty 57.4052, filled on the Dec 8 12:00 UTC bar
  (signal bar Dec 8 11:00, limit = its close), stop $58.25,
  MTM −$49.02 at the last bar. BTC/ETH: no signals.
* Idempotency: re-running the same day reports "no new bars"
  and leaves `paper_state.json` byte-identical (md5
  0f0f7b6c994da21e39782882b84e1056 before and after).

Note: the same HYPE long shows MTM −$54.77 in the replication
run and −$49.02 in the OOS state. Same entry price, same fill
bar — the difference is sizing: the replication book had
accumulated ~$1,171 of hammer-HYPE net by Dec 8, so it sizes
off ~$11.2k equity vs the OOS book's flat $10k. Both are
correct inside their own bookkeeping; the OOS book is the one
that counts going forward.

## What this does NOT prove

* The replication window is 99% the selection window. The
  graduation check above confirms the numbers are stable to
  a 2-day extension — it is not new evidence. The OOS clock
  is the evidence, and it has 1 open trade and 0 fills.
* The ALO model assumes a fill whenever a bar trades through
  the limit. A real post-only order can sit behind a queue at
  the same price and not fill on a touch. The 3bp/side
  haircut prices adverse selection, not queue position.
  If real maker fills run worse than modelled, forward
  results will overstate the edge — the fill counts in the
  tables above (entries filled/posted, exits filled/posted)
  are the audit trail to compare against real fill rates
  later.
* Sharpe/PF on the OOS slice are meaningless (0 trades) and
  are reported as 0.00, not hidden.
