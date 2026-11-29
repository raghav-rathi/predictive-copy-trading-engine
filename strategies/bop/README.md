# Balance of Power (Livshin) — `bop`

Balance of Power (BOP) is Igor Livshin's oscillator for
who controls the market — buyers or sellers — on each bar.
It measures where the close sits inside the bar's range:

    raw BOP = (close − open) / (high − low)

- **+1:** the bar opened at its low and closed at its high
  — buyers fully in control.
- **−1:** the mirror image — sellers fully in control.
- **0:** a doji, or a zero-range bar (guarded to 0 instead
  of dividing by zero).

## Mechanism

The raw per-bar value is noisy, so the signal line is its
EMA(14). The zero line is the control flip:

- **LONG** when smoothed BOP crosses above 0 (buyers take
  control).
- **SHORT** when smoothed BOP crosses below 0 (sellers
  take control).
- **Exit** on the opposite cross — a long is exited on the
  bar the line flips negative, which is also the bar a
  short would be entered (the harness exits first, then
  enters, at the next bar's open).

Entries are cross-based, so each flip fires on exactly one
bar and cannot re-fire while the line stays on one side of
zero. The harness executes a signal on bar *i* at bar
*i+1*'s open.

## Parameters (fixed, not tuned)

| Parameter | Value |
|---|---|
| BOP smoothing | EMA(14) of raw BOP |
| Entry / exit | zero-cross of smoothed BOP |
| ATR window | 14 |
| Hard stop | 2.0 × ATR |
| Trailing stop | 3.0 × ATR (chandelier) |
| Take-profit target | none |
| Max hold | 48 bars |
| Risk per trade | 1% of equity |
| Max leverage | 3.0× |
| Fee / slippage | 0.045% / 0.01% per side |
| Warmup | 30 bars |
| Sides | longs and shorts |

## Files

- `indicators.py` — raw BOP, EMA(14) smoothed BOP, ATR(14).
- `signals.py` — zero-cross long/short entries and exits.
- `risk.py` — house-standard `RiskConfig`, `WARMUP = 30`.
- `run_backtest.py` — batch-50 pinned-window runner
  (2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC).
- `test_bop.py` — 12 network-free tests on synthetic data.
- `BACKTEST.md` — results (a clear loser: combined
  -$22,049.17 on 3,845 trades; see the file for the honest
  verdict).
- `CALIBRATION.md` — spec corrections (none) and the
  raw-vs-smoothed flip-frequency diagnostic.

## Source

Balance of Power — Igor Livshin —
https://www.investopedia.com/terms/b/balanceofpower.asp

Note: this is distinct from the repo's existing
`balance_of_power` strategy, which smooths raw BOP with
SMA(14) and uses a 2.5×ATR trail / 150-bar max hold.
This slug (`bop`) is the EMA(14) Livshin implementation
with the house 3×ATR trail and 48-bar max hold.
