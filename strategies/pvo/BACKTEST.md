# Percentage Volume Oscillator (PVO) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last
bar 2026-11-29 13:00 UTC): 6,232 bars BTC/ETH, 6,230 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=30 bars.

## Results (shipped config: long on PVO crossing above 0,
short on PVO crossing below 0; exit on PVO crossing its
9-period signal line; 2xATR stop, 3xATR trail, 48-bar max
hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 490 | 42.2% | -$3,972.54 | -38.8% | -2.59 | -44.6% | -$8.11 | 0.74 | $3,940.99 |
| ETH | 522 | 41.0% | -$4,500.23 | -45.0% | -3.57 | -45.8% | -$8.62 | 0.70 | $3,292.43 |
| HYPE | 513 | 50.3% | +$1,293.25 | +14.4% | 0.87 | -20.3% | +$2.52 | 1.07 | $2,731.14 |
| **Combined** | **1,525** | **44.5%** | **-$7,179.52** | **-23.1%** | **-1.92** | **-28.4%** | **-$4.71** | **0.86** | **$9,964.56** |

Exit-reason breakdown: BTC signal 333 / stop 157; ETH
signal 364 / stop 158; HYPE signal 361 / stop 152.
Combined: signal 1,058, stop 467, max_hold 0. Net % is the
final-equity return ($30k combined -> $23,060.53); Net $ is
the sum of closed-trade PnL.

Per side (shipped run, grouped by side; sizing follows the
shared equity path, so these are attribution, not
standalone runs): longs 804 trades, 330 wins (41.0%), net
-$4,371.43; shorts 721 trades, 349 wins (48.4%), net
-$2,808.09. Both sides lose; shorts lose less.

## Verdict: a loser — volume momentum does not trade on the zero cross

Combined -$7,179.52 on 1,525 trades (win rate 44.5%, PF
0.86, Sharpe -1.92) is a clear loss, and it is not only a
fee story: gross PnL before the $9,964.56 of fees is just
+$2,785.04, and that is entirely HYPE (+$4,024 gross)
offsetting BTC (-$32 gross) and ETH (-$1,208 gross). The
edge, if any, is ~$1.83 gross per trade before costs --
nowhere near enough to survive 0.055% per side in fees.

Three facts pin down why:

1. **The zero cross whipsaws.** 1,525 trades in 8.5 months
   is ~6 trades a day across the three coins. PVO crosses
   zero constantly as volume oscillates around its own
   moving averages; each cross is treated as a regime
   change, but volume mean-reverts far faster than price
   trends. The signal-line exit does its job (69% of
   exits are signal exits, only 31% stops) -- the problem
   is the entries, not the exits.
2. **Both sides lose.** Longs -$4,371, shorts -$2,808.
   There is no directional asymmetry to salvage: the
   indicator is not picking up trend continuation in
   either direction on this window.
3. **HYPE is the only green coin and barely.** HYPE is
   +$1,293 (PF 1.07, Sharpe 0.87) while BTC and ETH lose
   39-45% of starting equity. A volume oscillator that
   only works on the newest, most volatile listing in one
   window is not a portable edge.

Honest read: do not trade this. PVO as specified -- zero
crosses for entries, signal-line crosses for exits -- is a
churn machine on 1h crypto volume. The diagnostic in
CALIBRATION.md (entries on signal-line crosses) is worse
still, so there is no nearby variant of this idea worth
rescuing. If volume is revisited, it should be as a
filter on a price-trend system, not as the trigger.

## Mechanism

indicators.py computes EMA12/EMA26 of volume, PVO =
(EMA12 - EMA26) / EMA26 * 100 (0 where EMA26 == 0), the
9-period EMA signal line, and ATR(14). signals.py fires
long_entry on PVO crossing above 0, short_entry on PVO
crossing below 0, long_exit on PVO crossing below its
signal line, short_exit on PVO crossing above it. The
harness executes each at the next bar's open. The house
2xATR stop / 3xATR trail sit behind the signal exits, with
a 48-bar max hold (never hit: 0 max_hold exits).

Source: Investopedia, Percentage Volume Oscillator --
https://www.investopedia.com/terms/p/percentage-volume-oscillator-pvo.asp

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 1,525 trades is a large sample for the combined figure,
  but the per-coin splits are not independent bets and the
  window is one regime (a long down-drift with sharp
  volume spikes).
- Volume on a perps venue is not the same as spot volume;
  wash/leverage-driven volume spikes may not carry the
  information PVO assumes from equities.
- Never tune the shipped parameters on this window.
