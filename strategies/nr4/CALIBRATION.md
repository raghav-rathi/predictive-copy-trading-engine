# NR4 Bracket Breakout — Calibration

Diagnostics on the same Hyperliquid 1h data as BACKTEST.md
(BTC/ETH/HYPE, pinned batch-50 window 2026-03-14 22:00 UTC
→ 2026-11-29 14:00 UTC, 6,232 bars BTC/ETH, 6,230 HYPE;
same costs/sizing, 2xATR stop, 3xATR trail, 24-bar max
hold). The diagnostic re-runs
`add_indicators(df, validity_bars=10**9)` -- everything
else stays fixed.

## Setup frequency (shipped config, validity 1 bar)

| Coin | NR4 bars | Armed-bracket bars | Long entries | Short entries | Trades |
|---|---|---|---|---|---|
| BTC | 1,750 | 3,001 | 438 | 441 | 575 |
| ETH | 1,757 | 3,001 | 420 | 402 | 540 |
| HYPE | 1,706 | 2,954 | 460 | 422 | 547 |
| **Combined** | **5,213** | **8,956** | **1,318** | **1,265** | **1,662** |

NR4 bars are ~28% of all bars -- the "contraction" is a
routine event on 1h crypto, not a rare setup. Entry
signals (2,583) exceed trades (1,662) because the harness
holds one position at a time and skips signals fired while
a trade is open. Long/short entries are near-balanced on
every coin.

## No-validity-window variant (diagnostic only)

Bracket never expires; it is only replaced when a newer
NR4 re-arms it. Entries are still level conditions on the
armed bracket, so a stale bracket can fire many bars after
its NR4 bar.

| Variant | Coin | Trades | Win% | Net $ | Sharpe | PF | Expectancy |
|---|---|---|---|---|---|---|---|
| No expiry | BTC | 1,056 | 25.1% | -$9,321 | -9.69 | 0.46 | -$8.83 |
| No expiry | ETH | 975 | 28.0% | -$7,932 | -5.40 | 0.63 | -$8.14 |
| No expiry | HYPE | 932 | 31.4% | -$7,110 | -4.88 | 0.67 | -$7.63 |
| No expiry | **Combined** | **2,963** | **28.0%** | **-$24,364** | — | **0.57** | — |
| 1 bar (shipped) | **Combined** | **1,662** | **32.3%** | **-$14,240** | **-3.97** | **0.72** | **-$8.57** |

## One-line verdict

- **No expiry:** combined -$24,364 on 2,963 trades -- a
  longer window just admits more failed breakouts off stale
  brackets; the worst variant tried.
- **1 bar (shipped):** combined -$14,240 on 1,662 trades --
  the least-bad variant, still a large loser.
- **Shipped decision:** keep the bracket validity at 1 bar
  as specified regardless. It was fixed before any backtest
  was run; the diagnostic is diagnostic only. No variant is
  profitable, so there is nothing to tune toward -- the edge
  is absent, not mis-parameterized. Do not ship a different
  validity on the strength of this diagnostic.

Cross-reference: batch 48's NR7 calibration ran an NR4
variant with validity 3 bars and a 48-bar max hold
(combined -$18,732 on 2,385 trades). The shipped NR4 here
differs in validity (1 bar) and max hold (24 bars), so the
figures are not directly comparable -- but the direction
agrees: every NR4 reading loses.

## Spec corrections found during implementation

- **None to the mechanism.** The NR4 test, the 1-bar
  bracket validity, the level-condition entries, and the
  opposite-entry exits are implemented exactly as
  specified.
- **WARMUP clarification:** WARMUP is 10 as specified, but
  the first entry cannot fire before bar 14 in practice:
  ATR(14) is NaN for the first 13 bars and the harness
  skips entries on a NaN ATR. The 10-bar warmup is
  therefore not the binding constraint; ATR(14) is.
  Documented here, not changed -- the shipped config stays
  WARMUP=10.
- **Entry form:** the brief states the entry as a level
  condition (c[i+1] > nr4_high), and that is what shipped.
  A crossed_above / crossed_below formulation is exactly
  equivalent here -- the previous bar's close is always
  inside or at the bracket, and on the NR4 bar itself a
  close can never exceed its own high -- but the level form
  is the specification as written.

## Audit

- **Lookahead audit:** no lookahead found. The NR4 test
  compares the current bar's range only against the three
  preceding bars; ATR(14) is Wilder smoothing; the bracket
  state machine only reads bars up to the current one;
  entries are level conditions on the armed bracket. The
  truncation test (`test_no_lookahead_truncation`) confirms
  indicator and signal values at bar j are identical
  whether computed on the full frame or on the frame
  truncated at j.
- **Source check:** the NR4 construction (narrowest range
  of 4, bracket = NR4 high/low, trade the breakout on the
  next bar) matches the cited Finetiq/Crabel reference.
  Two documented choices: bracket validity fixed at 1 bar
  (the next bar only, per the brief) and exits defined as
  the opposite entry signal (long_exit = short_entry,
  short_exit = long_entry, per the brief).
- **Tests:** 17/17 pass (`python3 -m unittest
  strategies.nr4.test_nr4`).
- **Runners agree:** `strategies/nr4/run_backtest.py` and
  `scripts/run_pinned_backtest50.py nr4` produce identical
  per-coin and combined numbers.
- **No parameter was tuned to PnL.** NR window stays 4,
  validity stays 1 bar, max hold stays 24.
