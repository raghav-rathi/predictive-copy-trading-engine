# Three River Bottom (long only)

Steve Nison's Three River Bottom: a bullish reversal pattern
from *Japanese Candlestick Charting Techniques* (1991), ch. 6
("Three Mountains and Three Rivers"). The long-only mirror of
batch 50's short-only Three Black Crows.

## Mechanism

After a decline, three "rivers" mark the bottom:

1. **First river (c1):** a long black candle with a long lower
   shadow — sellers push price down but it recovers off the low.
2. **Second river (c2):** a hammer that probes *below* c1's low
   and closes back up — the low is tested and rejected.
3. **Third river (c3):** a white candle closing above c2's close
   — buyers take control.

## Exact rules

Pattern completes on bar `i` over candles `i-2, i-1, i`
(columns `river_c1/2/3` from `indicators.py`):

| Leg | Rule |
|---|---|
| c1 (bar `i-2`) | Black (`c < o`), body `>= 0.5 x ATR(14)`, lower shadow `>= 1.0 x body` |
| c2 (bar `i-1`) | Hammer: body `<= 0.35 x range`, lower shadow `>= 2 x body`, low `< c1 low` |
| c3 (bar `i`) | White (`c > o`), body `>= 0.3 x ATR(14)`, close `> c2 close` |

Trend filter: c1's close must be below SMA(20) at c1's own bar
(the pattern must form in a decline — see CALIBRATION.md for
why the filter is judged at c1). The ATR thresholds for c1 and
c3 are judged against ATR(14) at the completion bar `i`.

| Signal | Rule |
|---|---|
| `long_entry` | Pattern completes on bar `i` AND in decline |
| `long_exit` | Close crosses below SMA(20) (the decline resumes) |
| `short_entry` / `short_exit` | Always False (long only) |

## Parameters

| Parameter | Value | Notes |
|---|---|---|
| SMA filter | 20 bars | trend filter + exit level |
| ATR | 14 (Wilder) | body thresholds |
| c1 body | >= 0.5 x ATR | |
| c1 lower shadow | >= 1.0 x body | |
| c2 hammer body | <= 0.35 x range | |
| c2 lower shadow | >= 2 x body | |
| c3 body | >= 0.3 x ATR | |
| Stop | 2xATR(14) | house standard |
| Trail | 3xATR(14) | chandelier |
| Max hold | 120 bars | 5 days |
| Risk / trade | 1% equity | 3x leverage cap |
| Fee + slippage | 0.045% + 0.01% per side | Hyperliquid base |
| Warmup | 60 bars | |

## Sources

- Steve Nison, *Japanese Candlestick Charting Techniques*
  (1991), ch. 6 ("Three Mountains and Three Rivers"). Book
  chapter — no URL was supplied for this source and none is
  invented here.

## Usage

From the repo root:

```bash
python3 -m unittest strategies.three_river_bottom.test_three_river_bottom -v
python3 strategies/three_river_bottom/run_backtest.py
```

## Honest caveats

- **The pattern is vanishingly rare on 1h bars:** 2 completions
  in 18,766 bars across the three coins (BACKTEST.md). Two
  trades cannot support any claim about the pattern — the
  +$76.26 combined result is noise, not edge.
- The hammer's body `<= 0.35 x range` rule is implied by the
  `lower shadow >= 2 x body` rule whenever the upper shadow is
  non-negative (see CALIBRATION.md); it is kept because the
  brief states it, not because it binds.
- No gap requirement: crypto trades 24/7, so the classic
  gap-down between the rivers is not required (documented
  deviation, see CALIBRATION.md).
