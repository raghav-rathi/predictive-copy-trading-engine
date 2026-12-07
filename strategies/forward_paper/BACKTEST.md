# Backtest — forward_paper (first forward week)

## ⚠️ OVERLAP DISCLOSURE — READ FIRST

**This week is NOT out-of-sample evidence for either strategy.**

The validation window (2026-12-01 00:00 → 2026-12-07 13:00 UTC)
overlaps the data both strategies were selected on: batch 57's
execution A/B window ran 2026-03-14 → 2026-12-06, and the
strategies' own batch windows (day_of_week_effect through
2026-11-28, hammer through 2026-12-01) end inside this week.
A positive print here proves the **harness works** — the replay
engine, the haircut cost model, the ledger writer, and the daily
CLI all run and agree exactly with the house backtest harness —
it proves nothing new about the strategies themselves. The first
genuinely out-of-sample week starts 2026-12-07. Judge
`day_of_week_effect` and `hammer` on the weeks after this one,
not on this one.

## Setup

- **Window**: 2026-12-01 00:00 → 2026-12-07 13:00 UTC (last
  cached bar), 158 bars/coin. Warmup indicators from 2026-11-01
  (720 bars). Trades only inside the window; the paper book starts
  flat on Dec 1.
- **Bars replayed**: 948 (158 bars × 3 coins × 2 strategies).
- **Cost model**: `maker_haircut` — maker 0.015%/side + 3bp/side
  adverse-selection haircut = **9bp round trip**, on every fill.
  Funding off. $10k per (strategy, coin) book ($60k total).
- **Engine cross-check**: the new replay engine was run against
  the house harness (`strategies/backtest.py run_backtest`) on the
  same frames, same risk, same start — all 12 (strategy, coin,
  variant) pairs agree **exactly** (trade count and net to the
  cent). See `forward_week_results.json`.
- Runner: `python3 strategies/forward_paper/validate_week.py`
  (both variants) or the daily CLI
  `python3 strategies/forward_paper/run_forward.py --as-of 2026-12-07 --out <ledger> [--cascade]`.

## Results — without cascade overlay

| Strategy | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Expectancy $ | Sharpe | MaxDD% |
|---|---|---|---|---|---|---|---|---|---|
| day_of_week_effect | 4 | 75.0 | **+1,161.23** | 1,176.95 | 15.73 | 12.13 | +290.31 | 10.13 | −1.1 |
| hammer | 3 | 33.3 | **−143.48** | −130.03 | 13.44 | 0.32 | −47.83 | −4.55 | −0.8 |
| **Combined** | **7** | **57.1** | **+1,017.75** | **1,046.92** | **29.17** | **4.23** | **+145.39** | **8.61** | **−0.6** |

Start $60,000 → end $61,017.75.

Per-coin splits:

| Strategy | Coin | Trades | Win% | Net $ | Gross $ | Fees $ |
|---|---|---|---|---|---|---|
| day_of_week_effect | BTC | 1 | 100.0 | +639.95 | +645.67 | 5.72 |
| day_of_week_effect | ETH | 1 | 100.0 | +418.01 | +422.93 | 4.92 |
| day_of_week_effect | HYPE | 2 | 50.0 | +103.26 | +108.34 | 5.08 |
| hammer | BTC | 1 | 0.0 | −105.71 | −100.00 | 5.71 |
| hammer | ETH | 2 | 50.0 | −37.77 | −30.03 | 7.73 |
| hammer | HYPE | 0 | — | 0.00 | 0.00 | 0.00 |

## Results — with cascade overlay

**Identical to the without-overlay run, trade for trade**:
7 trades, net +$1,017.75, same fills, same open positions.
The overlay vetoed **zero** entries this week. Cascade bars in
the window: BTC 3 (Dec 3 05:00, 09:00; Dec 4 22:00), ETH 2
(Dec 3 05:00, Dec 4 22:00), HYPE 0 — 16/12/0 stand-aside bars —
and no entry signal on any coin fell within 6 bars after any of
them. The dow Thursday shorts entered Dec 3 00:00, hours *before*
the Dec 3 cascades; the hammer longs entered Dec 2 17:00 and
Dec 3 14:00, outside every stand-aside window. So this week says
nothing about the overlay either way — it was a no-op, not a
verdict. (Batch 57's full-window read stands: the overlay helps
dow and hurts hammer; it is not a blanket rule.)

## The seven fills

| Strategy | Coin | Side | Entry | Exit | Gross $ | Fees $ | Net $ | Exit |
|---|---|---|---|---|---|---|---|---|
| dow | BTC | short | Dec 3 00:00 $58,904 | Dec 3 10:00 $53,211 | +645.67 | 5.72 | +639.95 | trail stop |
| dow | ETH | short | Dec 3 00:00 $1,646.20 | Dec 3 13:00 $1,523.66 | +422.93 | 4.92 | +418.01 | trail stop |
| dow | HYPE | short | Dec 3 00:00 $64.16 | Dec 3 13:00 $59.98 | +210.42 | 2.81 | +207.61 | trail stop |
| dow | HYPE | long | Dec 7 00:00 $62.40 | Dec 7 12:00 $59.92 | −102.08 | 2.27 | −104.35 | stop |
| hammer | BTC | long | Dec 2 17:00 $59,736 | Dec 2 23:00 $58,802 | −100.00 | 5.71 | −105.71 | stop |
| hammer | ETH | long | Dec 2 17:00 $1,671.90 | Dec 2 23:00 $1,642.54 | −100.00 | 5.08 | −105.08 | stop |
| hammer | ETH | long | Dec 3 14:00 $1,548.30 | Dec 4 02:00 $1,585.53 | +69.97 | 2.65 | +67.32 | trail stop |

What actually happened:

- **The Thursday shorts won on the Dec 3 flush.** All three
  exited via the 3xATR chandelier trail during the crash morning,
  not via the Friday 00:00 signal exit — the trail locked in the
  move as prices fell through the day. That is the trail doing
  its job, and it is also why the wins are large: the flush did
  the work, the calendar leg just happened to be short into it.
- **Hammer's two losing longs lost exactly the risked $100
  gross each.** The 1%-risk sizing on the 2xATR stop works as
  designed: a stopped-out hammer long costs $100 + ~$5 fees,
  no more. The third hammer long won $67.32 via the trail.
- **The Monday longs are still open** (see below) except HYPE,
  which stopped out at noon on Dec 7 for −$104.35.

## Open positions at window end (not counted as fills)

| Strategy | Coin | Side | Entry | Stop | MTM $ |
|---|---|---|---|---|---|
| day_of_week_effect | BTC | long | Dec 7 00:00 $46,405 | $46,143.80 | +11.47 |
| day_of_week_effect | ETH | long | Dec 7 00:00 $1,431.40 | $1,446.14 | +51.32 |

These two legs close in next week's run; their fills will be
dated with the Dec 7 entry and appended to the ledger then.
(The ETH stop sits above its entry because the chandelier trail
has already ratcheted up on the bounce.)

## Verdict — honest read

- **Sample size: 7 trades in 7 days.** The combined PF of 4.23,
  Sharpe of 8.61, and dow's PF of 12.13 are artifacts of
  annualizing 158 bars with almost no losing days — they are
  reported for completeness and should be **ignored** as evidence.
  Seven trades cannot validate or invalidate anything.
- **The week was thin, as expected for these strategies.**
  day_of_week_effect fires at most 2 legs/week/coin; hammer fired
  3 times in 3 coins in a crash week and went 1-for-3. Do not
  extend the window to inflate the count — the thinness is the
  finding.
- **The harness is validated.** Exact agreement with the house
  harness on all 12 pairs, the 9bp haircut charged on every fill
  (fees $29.17 on $1,046.92 gross), the ledger appends
  idempotently, and the no-lookahead tests pass. The machinery is
  ready for genuinely out-of-sample weeks.
- **What would change the verdict:** 4–8 more forward weeks.
  If dow keeps its Thursday-short edge and hammer keeps losing
  its full $100 risk on most longs, the graduation story splits —
  and the ledger will say so, losers included.
