# Volume Price Confirmation Indicator

Buff Dormeier's VPCI (2007 Dow Award). It asks whether volume
is confirming price: a price move that happens on rising
volume in the move's direction is confirmed; the same move
on falling volume is not.

- VWMA(n) = sum(close x volume, n) / sum(volume, n).
- VPC = VWMA(20) - SMA(20): when recent volume-weighted
  price sits above the plain 20-bar average, volume has been
  heavier at higher prices (accumulation); below it, heavier
  at lower prices (distribution).
- VPR = VWMA(5) / SMA(5): short-term price ratio.
- VM = SMA(volume, 5) / SMA(volume, 20): volume multiplier.
- VPCI = VPC x VPR x VM.
- Signal line = VWMA(VPCI, 5): the volume-weighted average
  of VPCI itself.

## Rules

- **Long entry:** VPCI crosses above its signal line while
  VPCI > 0 (volume confirms an up-move).
- **Short entry:** VPCI crosses below its signal line while
  VPCI < 0 (volume confirms a down-move).
- **Long exit:** VPCI crosses below its signal line.
- **Short exit:** VPCI crosses above its signal line.
- The sign condition on entries keeps the strategy from
  buying a signal-line cross that happens while VPCI is
  still negative (volume still confirming distribution),
  and the mirror for shorts. Exits are pure crosses — no
  sign condition — so a position closes as soon as volume
  stops confirming its direction.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 30 bars (VWMA(20) needs 20 bars, signal line 5 more).

All computation is causal: every value on bar i uses data
through bar i only.

## Sources

- Volume Price Confirmation Indicator (LuxAlgo):
  https://www.luxalgo.com/library/concept/vpci/

## Files

- `indicators.py` — VWMA/SMA components, VPC/VPR/VM, VPCI, signal line, ATR(14)
- `signals.py` — signal-line cross entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_vpci.py` — unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/vpci -v
python3 strategies/vpci/run_backtest.py
```

## Verdict

LOSER on the shipped window: -$10,847.25 on 1,600 trades
(combined Sharpe -3.71, MaxDD -37.7%, PF 0.71). All three
coins lose by similar amounts; the win rate (39.7%) looks
respectable but winners are much smaller than losers, and
the exit mix is signal-heavy (1,147 of 1,600 on the cross
back) — the volume-confirmation crossover whipsaws on 1h
crypto. See BACKTEST.md.

Paper only, no live execution.
