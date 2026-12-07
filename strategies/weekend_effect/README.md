# Weekend Effect (Friday momentum into the weekend)

Trade ONLY the weekend session, in the direction Friday
already went. The weekend (Friday 20:00 UTC → Monday
00:00 UTC) is the one stretch of the crypto week with no
traditional-market flow and the thinnest liquidity; the
hypothesis is that Friday's momentum carries through it.

- **Direction:** Friday's return, Friday 00:00 UTC open
  → Friday 19:00 UTC close. Long if positive, short if
  negative, nothing if exactly flat.
- **Entry:** signal on the Friday 19:00 bar, executed at
  the Friday 20:00 open (the harness executes a bar-i
  signal at bar i+1's open).
- **Exit:** signal on the Sunday 23:00 bar, executed at
  the Monday 00:00 open. One trade per weekend at most.
- **Volatility filter:** skip the weekend if the Friday
  19:00 bar's own 1h range (high − low) exceeds 2x
  ATR(14) — a violent Friday close is a news/liquidation
  hour, not a momentum read.
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  56-bar max hold (the leg is 52 bars; the hold is a
  backstop), 1% risk per trade, 3x leverage cap.

Parameters: ATR 14, filter multiple 2.0, entry Friday
20:00, exit Monday 00:00 — all fixed from the brief
before any backtest, none tuned to PnL. WARMUP 30 bars.

## Honest verdict: FAIL

Combined -$1,996.01 on 112 trades (win rate 34.8%, PF
0.64, Sharpe -1.39, maxDD -11.8%) under taker costs, and
-$1,873.26 under the maker-with-haircut model. Gross PnL
is -$1,325.44 (-21.7bp/trade): this loses BEFORE fees, so
it is not a fee story — Friday's direction reverses over
the weekend on average, worst on HYPE (-99.5bp gross per
trade, PF 0.29). It fails the ledger's cost hurdle both
ways (needs >+15bp/trade at taker; prints -32.7bp net)
and the maker-haircut graduation test (-30.7bp net). Do
not forward-paper it, and do not flip it into a
Friday-reversal variant on this window — that would be
fitting the sign to the same 38 weekends. See BACKTEST.md
for the per-coin numbers and CALIBRATION.md for how this
differs from `day_of_week_effect` (intraday weekday legs,
fixed direction) and `turn_of_month` (monthly, long-only).

Usage:

```python
from strategies.weekend_effect import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: weekend-only, Friday-direction
```

See BACKTEST.md for the 2026-03-14 → 2026-12-07
Hyperliquid 1h (BTC/ETH/HYPE, batch-58 pinned window)
results and CALIBRATION.md for the filter diagnostic and
the differences from the sibling calendar strategies.
