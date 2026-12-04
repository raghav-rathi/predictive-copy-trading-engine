# Delta-Neutral Funding Farm

Market-neutral funding harvest — **not a directional strategy**.
Hold ONE coin at a time as short perp + long spot (delta-neutral
by construction) on the coin with the highest 7-day average
funding rate. Funding is positive most hours on Hyperliquid, so
the short perp earns the funding rate while the long spot hedges
the price move. Switch coins only when the candidate's 7-day
average funding beats the held coin's by more than the 4-leg
switch cost over a 720-hour horizon; close to flat if the held
coin's 7-day average funding turns negative.

## Rules

- **Ranking:** 7-day (168h) rolling mean of the hourly funding
  rate per coin (BTC/ETH/HYPE), from the local funding cache.
- **Open:** flat and the top-ranked coin's 7d average > 0 → open
  the farm on that coin (short perp + long spot, $10,000
  notional, 1x).
- **Switch:** holding H and another coin's 7d average beats H's
  by more than the switch cost over 720h, i.e.
  (candidate − held) × 720h × $10,000 > $22.00 (a > 2.68
  APY-point gap) → close H and open the candidate.
- **Close:** the held coin's 7d average funding turns negative →
  flat.
- **Funding accrual:** each hour, funding PnL = $10,000 ×
  funding_rate of the held coin. Sign convention (verified
  against `strategies/funding_fade` and `strategies/backtest.py`
  `funding_pnl_usd`): funding_rate > 0 means **longs pay
  shorts**, so the SHORT perp EARNS +rate.
- **Costs:** open from flat / close to flat = 2 legs × $10,000
  × (0.045% taker + 0.01% slippage) = $11.00; switch = 4 legs =
  $22.00. A farm still open at the window end is closed at
  $11.00.
- **Timing:** the decision for bar i (from 7d averages through
  bar i) is applied at the end of bar i, so funding for hour i
  accrues to the coin held entering bar i. Notional is fixed at
  $10,000 (no compounding).
- Warmup 168 bars (one full 7-day averaging window).

All computation is causal: every 7d average on bar i uses
funding rows with t ≤ bar i only. The rolling mean is computed
on the full funding cache before merging, so it is valid from
the first candle bar whenever pre-window funding history exists.

## Column encoding (documented deviation)

This strategy is market-neutral, so the standard signal columns
encode farm state rather than a directional position:

- `long_entry` — open the farm (or open the new leg of a switch)
- `short_entry` — always False (unused)
- `long_exit` — close the farm to flat (or close the old leg of
  a switch)
- `short_exit` — always False (unused)
- `farm_coin` — coin held after this bar's signal (None if flat)
- `farm_action` — "open" / "close" / "switch" / "hold" / "flat"

The custom runner reads `farm_coin` / `farm_action` directly.

## Sources

- Delta-neutral funding farm (paper/STRATEGY_RESEARCH.md §3):
  research note in this repo.
- djienne/delta_neutral_hyperliquid_perp_spot:
  https://github.com/djienne/delta_neutral_hyperliquid_perp_spot

## Files

- `indicators.py` — funding merge + 7d averages + ranking
- `signals.py` — farm state machine (open/switch/close)
- `risk.py` — farm parameters (notional, costs, horizon,
  threshold) + registration-only RiskConfig
- `test_delta_neutral_funding_farm.py` — 16 unit tests,
  synthetic data only
- `run_backtest.py` — custom funding-accrual runner (does NOT
  use the directional harness)
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/delta_neutral_funding_farm -v
python3 strategies/delta_neutral_funding_farm/run_backtest.py
```

## Verdict

NET POSITIVE yield: +$396.04 on $10,000 over the 8.7-month
window (5.46% APY), 97.7% of hours invested, 11 switches. The
farm earned $660.04 of funding and paid $264.00 in switch/open/
close costs. HYPE did almost all the work (4,920 of 6,206
invested hours, $552.83 of funding) — its 7d average funding
never went negative all window while BTC/ETH each spent ~570
hours negative. The yield is real but modest and
HYPE-regime-dependent; see BACKTEST.md.

Paper only, no live execution.
