# Balance of Power (Livshin) — Calibration

Diagnostic on the same Hyperliquid 1h data as BACKTEST.md
(BTC/ETH/HYPE, pinned batch-50 window 2026-03-14 22:00 UTC
→ 2026-11-29 14:00 UTC, 6,232 bars BTC/ETH, 6,230 HYPE;
same costs/sizing, 2xATR stop, 3xATR trail, 48-bar max
hold). The shipped config was fixed before any backtest
was run; everything here is diagnostic only and the
shipped config stays as specified.

## Spec corrections

None. The spec was implementable exactly as written:

- Raw BOP = (C − O) / (H − L), zero-range bar guarded to 0.
- Smoothed BOP = EMA(14) of raw BOP, via `strategies.base.ema`
  (pandas `ewm(span=14, adjust=False, min_periods=14)`).
- Entries/exits via `base.crossed_above` / `crossed_below`
  against the scalar level 0.
- Risk exactly the house standard with `max_hold_bars=48`
  and `WARMUP = 30`.

Two implementation notes, neither a correction:

- `crossed_above`/`crossed_below` compare against the
  previous bar's value, so the first 13 bars (NaN EMA)
  can never fire a signal; the 30-bar warmup covers this
  anyway.
- This slug (`bop`) is distinct from the existing
  `balance_of_power` strategy, which smooths raw BOP with
  SMA(14), uses a 2.5xATR trail and a 150-bar max hold.
  Nothing was imported from or changed in that strategy.

## Diagnostic: raw vs smoothed BOP flip frequency

| Coin | Raw BOP sign changes | Smoothed BOP crosses | Trades | Avg hold |
|---|---|---|---|---|
| BTC | 3,286 | 1,344 | 1,341 | 4.2 h |
| ETH | 3,342 | 1,290 | 1,287 | 4.3 h |
| HYPE | 3,219 | 1,219 | 1,217 | 4.8 h |

EMA(14) removes ~60% of the raw BOP's sign changes, but
~1,300 crosses per coin remain — a flip every ~4.6 bars
on average. The three trades missing from the cross count
per coin are crosses inside the 30-bar warmup or on the
final bar (never executed). The average hold of 4–5 hours
means the strategy is effectively trading the noise band
of the oscillator: each flip pays ~0.11% round-trip in
fees + slippage, and with a ~22% win rate and PF 0.51–0.73
the gross PnL is already negative before costs
(BTC -$2,945.36, ETH -$895.11, HYPE -$2,284.13; combined
-$6,124.60 vs $15,924.57 fees). This is not a fee story;
the entries lose on their own and the turnover makes it
worse.

No max_hold exit fired on any coin (0 of 3,845 trades),
so the 48-bar cap never binds — the signal exits dominate
(3,153 of 3,845, 82%), with the 2xATR stop taking the
rest (692).

## Audit

- **Lookahead audit:** no lookahead found. Raw BOP uses
  only the bar's own OHLC; the EMA uses only bars up to
  and including the current one; signals are cross-based
  on the smoothed line. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator and
  signal values at bar j are identical whether computed on
  the full frame or on the frame truncated at j.
- **Source check:** the mechanism matches the cited
  source — Livshin's BOP is (close − open) / (high − low)
  with the zero line as the buyers/sellers control flip;
  Investopedia's BOP page is the reference. The 14-bar
  smoothing and the zero-cross trigger are the shipped
  spec, not a literature prescription; Livshin himself
  smoothed the raw BOP (originally with a moving average)
  and traded the zero line.
- **Tests:** 12/12 pass (`python3 -m unittest
  strategies.bop.test_bop`), including hand-checked raw
  BOP values (+1 / −1 / 0 / ±0.25), the zero-range guard,
  EMA convergence on constant series, and exact cross
  bars (24 and 44) derived in closed form from the EMA
  recursion.
- **No parameter was tuned to PnL.** All parameters are
  the fixed spec; the diagnostic above was computed after
  the backtest and changes nothing.
