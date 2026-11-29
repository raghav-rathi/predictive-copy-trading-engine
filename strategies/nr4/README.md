# NR4 Bracket Breakout

Toby Crabel's narrow-range idea: volatility contracts, then
expands. A bar whose range is strictly narrower than each
of the previous three bars (NR4) marks the contraction; a
close breaking out of that bar's high/low on the very next
bar is the expansion trade. If the next bar closes inside
the bracket, the setup expires -- there is no second
chance from that bracket.

- **NR4:** range[i] strictly less than each of range[i-3..i-1]
  (narrowest range of the last 4 bars including the current one)
- **Bracket:** the NR4 bar's high/low arm a bracket live on
  the NR4 bar itself and the NEXT bar only. A newer NR4
  re-arms the bracket (replaces the old levels, restarts the
  1-bar clock).
- **Long:** the next bar's close is ABOVE the NR4 high
- **Short:** the next bar's close is BELOW the NR4 low
- **Inside close:** no entry -- the setup expires
- **Exit:** the opposite entry signal (long_exit =
  short_entry, short_exit = long_entry). 2xATR hard stop,
  3xATR trail, 24-bar max hold behind them.
- **Risk:** 2xATR hard stop, 3xATR chandelier trail, 24-bar
  max hold, 1% risk/trade, 3x leverage

Parameters: NR window 4 bars, bracket validity 1 bar,
ATR(14) for risk. Entries are LEVEL conditions on the
armed bracket (c > nr4_high / c < nr4_low), exactly as
specified -- not crosses. A level condition cannot
double-fire here: the bracket is live for exactly one bar
after the NR4 bar, and on the NR4 bar itself a close can
never exceed its own bar's high (or fall below its own
low). A crossed_above / crossed_below formulation would be
exactly equivalent.

Deviations / implementation notes (all documented, none
tuned to PnL):

- The armed bracket columns are set on the NR4 bar itself as
  well as the next bar (needed so the level test has a
  bracket to compare against on the entry bar). A close can
  never cross its own bar's high, so this adds no entries.
- A newer NR4 re-arms the bracket even mid-validity, per the
  brief; the old bracket's pending breakout is abandoned.
- WARMUP is 10 as specified, but ATR(14) is NaN for the
  first 13 bars and the harness skips entries on a NaN ATR,
  so the first entry cannot fire before bar 14 in practice.
  See CALIBRATION.md.

Source: Toby Crabel NR4 — Finetiq Systems
https://ideas.finetiqsystems.com/en/ideas/crabel-nr4-orb/

This is the distinct 4-bar variant of the NR7 system in
`strategies/atr_expansion_breakout/` (batch 48); that
strategy is untouched.

Usage:

```python
from strategies.nr4 import indicators, signals, risk

df = indicators.add_indicators(df)  # nr_n=4, validity_bars=1 default
sig = signals.add_signals(df)
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-29 Hyperliquid 1h
(BTC/ETH/HYPE, batch-50 pinned window) results and
CALIBRATION.md for the setup-frequency counts and the
no-validity-window diagnostic.
