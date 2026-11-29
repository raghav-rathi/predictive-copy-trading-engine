# Opening Range Breakout (Crabel)

Toby Crabel's opening-range breakout, traded in the
breakout direction: each UTC day's first four hourly bars
(00:00-03:00 UTC) define the opening range; in the five
bars after the range completes (04:00-08:00 UTC), a close
beyond the range on a Stretch-sized bar enters in the
direction of the break. The sibling strategy `orb_fade`
(batch 49) trades the same range in the opposite
direction -- it fades the break; this one rides it.

## Mechanism

1. **Opening range (OR):** `or_high` = max high of the
   00:00, 01:00, 02:00, 03:00 UTC bars; `or_low` = min low
   of the same four bars. The levels are NaN on the range
   bars themselves and forward-filled from 04:00, so the
   range is only tradeable once the 03:00 bar has closed.
2. **Stretch:** the 10-bar average of
   `min(H - O, O - L)`, computed over the 10 bars strictly
   before the current bar (see CALIBRATION.md for why the
   breakout bar itself is excluded). A breakout bar must
   have a full range (`H - L`) at least the Stretch -- a
   volatility filter so that a drift across the level on a
   tiny bar does not count.
3. **Entry (04:00-08:00 UTC only):** LONG when a bar
   closes above `or_high` and its range >= Stretch; SHORT
   when a bar closes below `or_low` and its range >=
   Stretch. The entry is a level condition on the close,
   not a cross, so a breakout closing on the 04:00 bar
   itself is picked up. One entry per day per side at
   most (first qualifying bar only).
4. **Exit:** LONG exits on a close below `or_low`
   (failed breakout) or when the next day's range
   completes (the 04:00 bar of the next UTC day, when the
   new range is exposed); SHORT mirrors on a close above
   `or_high`. Behind these sit the house 2xATR hard stop,
   3xATR chandelier trail, and 24-bar max hold.

## Parameters

| Parameter | Value | Notes |
|---|---|---|
| OR bars | 4 (00:00-03:00 UTC) | Fixed from source |
| Entry window | 5 bars (04:00-08:00 UTC) | First 5 bars after the range completes |
| Stretch length | 10 bars | Mean of min(H-O, O-L) over prior 10 bars |
| ATR window / stop / trail | 14 / 2.0x / 3.0x | House standard |
| Take-profit target | None | |
| Max hold | 24 bars | ~One UTC day |
| Risk per trade | 1% of equity | On the 2xATR stop distance |
| Max leverage | 3.0x | Notional cap |
| Fee / slippage | 0.045% / 0.01% per side | Hyperliquid base taker |
| Warmup | 30 bars | OR (4) + ATR (14) + margin |

## Files

- `indicators.py` -- OR levels, Stretch, `new_day` flag.
- `signals.py` -- breakout entries (level condition +
  Stretch filter + entry window + one-per-day-per-side)
  and exits (failed breakout / next-day reset).
- `risk.py` -- house-standard `RiskConfig` + `WARMUP`.
- `run_backtest.py` -- pinned batch-50 window runner
  (local cache only, funding off).
- `test_orb_breakout.py` -- 18 network-free tests on
  synthetic data.
- `BACKTEST.md` -- results and honest verdict.
- `CALIBRATION.md` -- spec corrections found during
  implementation and the Stretch-filter diagnostic.

## Source

Crabel NR4 / Opening Range Breakout --
https://ideas.finetiqsystems.com/en/ideas/crabel-nr4-orb/

## Backtest summary

Batch-50 window (2026-03-14 22:00 UTC → 2026-11-29
14:00 UTC; 6,232 bars BTC/ETH, 6,230 HYPE; $10k per coin):
combined 502 trades, 36.7% win rate, **-$2,063.46**
(PF 0.92, Sharpe -0.62, MaxDD -12.1%). HYPE is the only
winner (+$934.51); BTC -$1,529.98, ETH -$1,468.00. See
BACKTEST.md -- the verdict is a loser, and the stops (346
of 502 exits) say the breakouts mostly do not follow
through.
