# Permutation Entropy Regime Filter

Bandt & Pompe (2002) normalized permutation entropy over a
rolling 60-bar window of log returns, ordinal patterns of
order m=4 (24 patterns), used as a regime gate on EMA(12) /
EMA(26) cross entries. Low entropy = ordered / structured
returns (a clean trend regime); high entropy = random returns.
The strategy only trades while the market is structured and
sits flat when it is not.

## Rules

- **Permutation entropy:** for each 4-return window, take the
  ordinal (rank) pattern; count pattern frequencies over the
  rolling 60-bar window (57 patterns); `PE = -sum(p*ln p) /
  ln(24)`, in [0, 1]. PE = 0 for a perfectly monotonic run,
  PE ~ 1 for white noise.
- **Long entry:** EMA(12) crosses above EMA(26) ONLY while
  PE < 0.75.
- **Short entry:** EMA(12) crosses below EMA(26) ONLY while
  PE < 0.75.
- **Long exit:** opposite cross, or PE rising above 0.85.
- **Short exit:** opposite cross, or PE rising above 0.85.
- Entries are edge-based (the EMA cross bar only). Flat in
  high-entropy regimes.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 70 bars (60-bar PE window + margin).

Pattern IDs use the Lehmer (factorial number system) code of
the rank tuple; rolling counts come from one-hot encoding plus
a cumulative-sum difference -- no per-bar Python loop over the
window. Ties in returns break by position (stable argsort).

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- Permutation entropy trend indicator (AlgoEdge Insights):
  https://algoedgeinsights.beehiiv.com/p/i-tested-a-physics-indicator-that-claims-to-spot-clean-trends-here-s-what-it-really-measures
- Bandt & Pompe (2002), permutation entropy.

## Files

- `indicators.py` — pattern IDs / rolling PE / EMA(12, 26)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_entropy_regime.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/entropy_regime -v
python3 strategies/entropy_regime/run_backtest.py
```

## Verdict

FLAT on the shipped window: 0 trades, $0.00. The gate never
opens — normalized PE on 1h crypto returns never drops below
0.834 (mean 0.936), so the 0.75 entry threshold is never
reached in 8.7 months despite 111–118 EMA crosses per coin.
The threshold does not transfer to hourly crypto; opening the
gate in the sweep does not reveal an edge either (gate-off
alternate: -$76, PF 1.00). See BACKTEST.md.

Paper only, no live execution.
