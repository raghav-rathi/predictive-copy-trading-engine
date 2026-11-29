# ADXR — Wilder Average Directional Movement Rating — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last
bar 2026-11-29 13:00 UTC): 6,232 bars BTC/ETH, 6,230 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=40 bars.

## Results (shipped config: DI cross gated on rising ADXR;
2xATR stop, 3xATR trail, 48-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 83 | 22.9% | -$2,311.08 | -23.1% | -2.91 | -26.4% | -$27.84 | 0.38 | $797.73 |
| ETH | 76 | 22.4% | -$1,467.66 | -14.7% | -1.48 | -19.2% | -$19.31 | 0.60 | $672.80 |
| HYPE | 89 | 31.5% | +$708.02 | +7.1% | 0.77 | -13.9% | +$7.96 | 1.17 | $486.26 |
| **Combined** | **248** | **25.8%** | **-$3,070.73** | **-10.2%** | **-1.76** | **-11.3%** | **-$12.38** | **0.74** | **$1,956.79** |

Exit-reason breakdown: BTC stop 55 / signal 27 / max_hold 1;
ETH stop 48 / signal 28 / max_hold 0; HYPE stop 52 / signal
36 / max_hold 1. Combined: stop 155, signal 91, max_hold 2.
Net % is the final-equity return ($30k combined ->
$26,929.27); Net $ is the sum of closed-trade PnL.

Per side (shipped run, grouped by side; sizing follows the
shared equity path, so these are attribution, not
standalone runs): longs 124 trades, 33 wins (26.6%), net
-$541.08 (BTC -$1,426.03, ETH -$1,293.17, HYPE
+$2,178.12); shorts 124 trades, 31 wins (25.0%), net
-$2,529.64 (BTC -$885.06, ETH -$174.49, HYPE -$1,470.10).
The only winning cell in the whole table is HYPE longs.

## Verdict: a loser. The ADXR gate filters, but it filters toward bigger losses

Combined -$3,070.73 on 248 trades (win rate 25.8%, PF 0.74,
Sharpe -1.76) is a plain loss, and it is not a fee story:
gross PnL before the $1,956.79 of fees is -$1,113.94. The
system loses even at zero fees.

1. **The stop does most of the exiting, again.** 155 of
   248 trades (62%) die on the 2xATR stop; only 91 exit on
   the opposite DI cross. Entries that are supposed to
   catch strengthening trends mostly get stopped out --
   the cross fires, price reverses more than 2 ATR against
   the trade, and the trend never materializes. A
   trend-strength filter that still loses 62% of trades to
   the stop is not measuring trend strength.
2. **The gate helps, but not enough.** Ungated DI crosses
   on the same window lose -$9,025.67 on 1,459 trades (see
   CALIBRATION.md). The gate cuts 83% of trades and saves
   ~$5,955, and flips HYPE from -$1,495 to +$708. But the
   trades that survive the gate are worse per trade on BTC
   (-$27.84 expectancy gated vs -$10.64 ungated): the
   filter keeps the entries that look strongest and they
   still fail. Selectivity is not edge here.
3. **One winning cell, and it is HYPE longs.** HYPE longs
   are +$2,178.12 (19/46 wins); every other side/coin cell
   is negative, including HYPE shorts at -$1,470.10. A
   system whose only profit is one side of one coin in one
   window is noise until proven otherwise.
4. **Shorts carry the loss.** Shorts lose -$2,529.64 vs
   longs -$541.08, with nearly identical win rates
   (25.0% vs 26.6%). In a window where the desk's own
   BTC/ETH shorts were the working side, this system's
   shorts lost the most -- the entries are late: by the
   time ADXR is rising after a -DI cross, the move is
   largely done and the stop is what remains.

Honest read: do not ship, do not size up, do not tune the
gate threshold or the ADXR lag to rescue this window --
that would be fitting noise. The mechanism is faithfully
implemented and tested; the market simply does not pay
for DI crosses gated on rising ADXR in this window.

## Mechanism

indicators.py computes Wilder ADX(14), +DI(14), -DI(14)
via `strategies.base.adx`, then ADXR[i] = (ADX[i] +
ADX[i-14]) / 2 and adxr_rising = ADXR[i] > ADXR[i-1], plus
ATR(14) for risk. signals.py fires long_entry on a +DI
cross above -DI with ADXR rising, short_entry on a -DI
cross above +DI with ADXR rising; exits are the opposite
DI cross with no ADXR gate. The harness executes each
signal at the next bar's open. The house 2xATR stop /
3xATR trail sit behind the signal exits, with a 48-bar
max hold.

Source: J. Welles Wilder, "New Concepts in Technical
Trading Systems" (1978) -- https://www.investopedia.com/terms/a/adx.asp

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 248 trades is a real sample for the combined figure, but
  the per-side/per-coin splits (39-46 trades each) are
  thin, and the three coins are not independent bets.
- The 2xATR stop dominates exits (62%): the result is
  sensitive to the stop width, which is a house parameter,
  not part of the ADXR hypothesis.
- WARMUP=40 is exactly sufficient for ADXR validity (see
  CALIBRATION.md) -- zero margin if a future cache's first
  bars have different NaN structure.
- Never tune the shipped parameters on this window.
