# Three Black Crows — Calibration

Pattern-frequency and relaxed-variant diagnostics on the
same Hyperliquid 1h data as BACKTEST.md (BTC/ETH/HYPE,
pinned batch-50 window 2026-03-14 22:00 UTC →
2026-11-29 14:00 UTC, 6,232 bars BTC/ETH, 6,230 HYPE;
same costs/sizing, 2xATR stop, 3xATR trail, 24-bar max
hold). The diagnostic re-runs `add_signals(df,
require_open_within_body=False)` — everything else stays
fixed. The shipped config was fixed from the pattern
definition before any backtest was run; the variant is
diagnostic only.

## Spec corrections / implementation notes

- **No spec correction was needed.** The brief was
  implementable exactly as written; no parameter was
  changed, relaxed, or re-interpreted for PnL reasons.
- **Clarification 1 — which bars the opens-within-body
  rule applies to.** The rule is applied to bars i−1
  (vs i−2) and i (vs i−1). Bar i−2, the first crow, has
  no prior crow bar in the pattern, so no
  opens-within-body condition is imposed on it. This is
  the only reading consistent with "each opens within
  the prior candle's body" for the 2nd and 3rd crows.
- **Clarification 2 — inclusive bounds.** "O[i] between
  C[i−1] and O[i−1]" is implemented inclusively
  (min <= O <= max). An open exactly on the prior
  body's edge counts as inside.
- **Clarification 3 — short_exit scope.** short_exit is
  set on every bullish-close bar (C > O). The harness
  only consults short_exit while a short is open, so in
  effect it fires on the first bullish close after
  entry, exactly as specified. A bullish bar while flat
  is a no-op.
- **Clarification 4 — H == L guard.** A zero-range bar
  (doji, H == L) can never be a crow: body is 0 and the
  range > 0 guard excludes it. Covered by
  `test_doji_zero_range_not_a_crow`.

## Pattern frequency (diagnostic)

| Coin | Bars | Long-bodied down bars | Strict crows | Relaxed crows |
|---|---|---|---|---|
| BTC | 6,232 | 750 (12.0%) | 2 | 5 |
| ETH | 6,232 | 687 (11.0%) | 3 | 7 |
| HYPE | 6,230 | 806 (12.9%) | 4 | 10 |
| **Combined** | **18,694** | **2,243** | **9** | **22** |

Strict pattern bars (UTC): BTC 2026-07-15 02:00,
2026-08-19 02:00; ETH 2026-07-02 06:00, 2026-09-14
23:00, 2026-10-28 12:00; HYPE 2026-05-13 11:00,
2026-06-26 10:00, 2026-10-28 12:00, 2026-10-29 01:00.
The opens-within-body rule is the binding constraint:
dropping it roughly doubles to triples the pattern
count (9 → 22), while long-bodied down candles alone
are ~12% of bars. The strict pattern is a
~once-a-month-per-coin event on 1h bars.

## Relaxed variant (no opens-within-body rule)

| Variant | Coin | Trades | Win% | Net $ | Sharpe | PF | Expectancy | Fees |
|---|---|---|---|---|---|---|---|---|
| Strict (shipped) | BTC | 2 | 0.0% | -$68.74 | -1.37 | 0.00 | -$34.37 | $28.68 |
| Strict (shipped) | ETH | 3 | 33.3% | -$104.32 | -1.31 | 0.09 | -$34.77 | $21.77 |
| Strict (shipped) | HYPE | 4 | 25.0% | -$12.71 | -0.21 | 0.77 | -$3.18 | $20.29 |
| Strict (shipped) | **Combined** | **9** | **22.2%** | **-$185.77** | **-1.59** | **0.22** | **-$20.64** | **$70.73** |
| Relaxed | BTC | 5 | 0.0% | -$216.18 | -1.73 | 0.00 | -$43.24 | $54.67 |
| Relaxed | ETH | 7 | 42.9% | -$116.00 | -0.63 | 0.47 | -$16.57 | $48.89 |
| Relaxed | HYPE | 9 | 22.2% | -$195.40 | -1.39 | 0.33 | -$21.71 | $41.76 |
| Relaxed | **Combined** | **21** | **23.8%** | **-$527.57** | — | **0.27** | **-$25.12** | **$145.31** |

(21 relaxed trades vs 22 relaxed patterns: one pattern
fired while a position from the previous pattern was
still open, so the harness skipped it.)

## One-line verdict

- **Strict (shipped):** 9 trades, -$185.77 — too rare
  to matter, negative on the only sample it produced.
- **Relaxed:** 21 trades, -$527.57 (PF 0.27) — loosening
  the pattern finds more losing trades, not edge. The
  opens-within-body rule is not the problem; the
  pattern itself does not pay on 1h crypto in this
  window.
- **Shipped decision:** keep the strict pattern as the
  registry config regardless. The diagnostic was not
  tuned toward, and neither variant is tradeable.

## Audit

- **Lookahead audit:** no lookahead found. Every
  indicator column is a pure function of bars up to
  and including the current bar (shifts only look
  backward); the truncation test
  (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether
  computed on the full frame or on the frame truncated
  at j.
- **Source check:** the pattern definition (three
  long-bodied down candles, descending closes, opens
  within the prior body; exit on the first bullish
  close) matches the cited Nison / Investopedia
  description. The classic pattern is defined on daily
  bars; this build applies it to 1h bars as briefed.
- **Tests:** 14/14 pass (`python3 -m unittest
  strategies.three_black_crows.test_three_black_crows`).
- **Runners agree:** `run_backtest.py` and
  `scripts/run_pinned_backtest50.py three_black_crows`
  produce identical per-coin and combined figures.
- **No parameter was tuned to PnL.** Body 60%,
  close-in-bottom-25%, and the opens-within-body rule
  are fixed from the brief before any backtest was run.
