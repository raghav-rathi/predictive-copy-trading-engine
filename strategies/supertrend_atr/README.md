# Supertrend (ATR)

Supertrend (Olivier Seban): an ATR band that ratchets with the
trend state. The close crossing the active band flips the state,
and the trade follows the state — long while up, short while
down.

## Rules

- **ATR:** Wilder ATR(10).
- **Basic bands:** HL2 ± 3.0 × ATR, HL2 = (H + L) / 2.
- **Final bands (ratchet):** in an up-state the final lower band
  is max(basic lower, prev final lower) and the final upper
  resets to basic upper; in a down-state the final upper band
  is min(basic upper, prev final upper) and the final lower
  resets to basic lower.
- **State flip:** close below the final lower band → down-state;
  close above the final upper band → up-state. The flip is
  checked against the current bar's final band.
- **Long entry:** state flips to up (edge-based).
- **Short entry:** state flips to down (edge-based).
- **Long exit:** state flips to down (same bar as a short entry).
- **Short exit:** state flips to up (same bar as a long entry).
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 60 bars (ATR(10) + band ratchet + margin).

All computation is causal: every value on bar i uses data
through bar i only.

## Sources

- Supertrend (LuxAlgo):
  https://www.luxalgo.com/library/concept/supertrend/
- Olivier Seban, Supertrend (original indicator).

## Files

- `indicators.py` — ATR(10), basic/final bands, state, line
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_supertrend_atr.py` — 13 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/supertrend_atr -v
python3 strategies/supertrend_atr/run_backtest.py
```

## Verdict

NET NEGATIVE on the shipped window: −$1,580.12 combined on 484
trades (Sharpe −0.41, MaxDD −14.1%, PF 0.93). HYPE is the only
winner (+$2,425.22, PF 1.28); BTC loses −$2,472.78 (PF 0.66)
and ETH −$1,532.57 (PF 0.81). The 2xATR stop sits inside the
3xATR band, so the stop fires before the band can flip — 477
of 484 exits are stops, 7 are signal flips. See BACKTEST.md
for the honest caveats.

Paper only, no live execution.
