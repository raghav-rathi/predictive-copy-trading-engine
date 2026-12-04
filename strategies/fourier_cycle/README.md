# Rolling FFT Dominant Cycle

Rolling 128-bar FFT on detrended log closes (John Ehlers
cycle-measurement lineage): each bar, the spectrum of the last
128 log closes is computed, the dominant cycle is the bin with
the largest power among periods 8–64 bars, and the trade is
taken in the direction the cycle is travelling — long while the
cycle phase is in its rising quadrant and advancing, short on
the mirror. A spectral-concentration filter (peak power / total
power) keeps the strategy out when no cycle dominates the
spectrum, and EMA(50) is the trend filter.

## Rules

- **Window:** 128 bars of log closes, least-squares linear
  detrend, real FFT.
- **Dominant period:** 128 / k_dom, k_dom = argmax power over
  bins k=2..16 (periods 64..8 bars).
- **Spectral concentration:** peak bin power / total power over
  bins k=1..64 (DC excluded); 0 on a flat window.
- **Cycle phase:** angle of the dominant FFT bin; dphase is the
  per-bar advance of the unwrapped phase.
- **Long entry:** phase in (−π/2, +π/2) AND dphase > 0 AND
  concentration > 0.25 AND close above EMA(50), first bar of the
  condition only (edge-based, one entry per phase turn).
- **Short entry:** the mirror — |phase| > π/2 AND dphase < 0 AND
  concentration > 0.25 AND close below EMA(50), first bar only.
- **Long exit:** dphase ≤ 0 OR concentration < 0.15.
- **Short exit:** dphase ≥ 0 OR concentration < 0.15.
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 180 bars (128-bar FFT window + EMA(50) + margin).

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- Fourier Analysis of Market Cycles (Quantopia):
  https://www.quantopia.net/time-series/fourier-analysis-market-cycles/
- John Ehlers cycle measurement (dominant cycle / DFT spectral
  estimation lineage).

## Files

- `indicators.py` — rolling FFT features + EMA(50) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_fourier_cycle.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/fourier_cycle -v
python3 strategies/fourier_cycle/run_backtest.py
```

## Verdict

NET POSITIVE on the shipped window: +$3,384.27 combined on 264
trades (Sharpe 1.55, MaxDD −6.6%, PF 1.27). HYPE carries it
(+$2,866.86, PF 1.56, Sharpe 2.42); ETH adds +$1,102.33 (PF
1.34); BTC loses −$584.92 (PF 0.86). The result is HYPE-heavy
and the short leg barely fires in practice (14 of 264 trades,
all net-negative) — see BACKTEST.md for the honest caveats.
This is the second net-positive directional batch result after
batch 43, and it is still one window on three coins.

Paper only, no live execution.
