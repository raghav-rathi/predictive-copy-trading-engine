# Inverse Fisher Transform of RSI(5)

Inverse Fisher Transform of RSI(5) (John Ehlers, "Using the
Fisher Transform", Stocks & Commodities Nov 2002, and "The
Inverse Fisher Transform", May 2004): a fast RSI is centred,
smoothed with a linearly-weighted moving average, and squashed
through the tanh into a bounded oscillator in [-1, 1]. The
oscillator pins near +-1 most of the time and snaps through
zero on reversals — the crossings of +-0.5 are the trade
triggers.

## Rules

- **Value1** = 0.1 * (RSI(close, 5) - 50).
- **Value2** = WMA(Value1, 9), weights 1..9 (newest bar weight 9).
- **IFish** = (exp(2*Value2) - 1) / (exp(2*Value2) + 1) = tanh(Value2),
  in [-1, 1].
- **Long entry:** IFish crosses above +0.5, first bar only
  (edge-based).
- **Short entry:** IFish crosses below -0.5, first bar only.
- **Long exit:** IFish crosses below -0.5 (the short-entry bar).
- **Short exit:** IFish crosses above +0.5 (the long-entry bar).
- Always-in flip system: the exit of one side is the entry of
  the other, so the harness flips the position on the same bar
  (exit at bar i+1 open, then entry at bar i+1 open).
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 60 bars (first valid IFish is bar 8; 60 for margin).

All computation is causal: every value on bar i uses closes
through bar i only.

## Sources

- The Inverse Fisher Transform (Ehlers, Stocks & Commodities
  May 2004):
  https://c.mql5.com/forextsd/forum/153/the_inverse_fisher_transform.pdf
- John Ehlers, "Using the Fisher Transform", Stocks &
  Commodities Nov 2002.

## Files

- `indicators.py` — RSI(5), Value1/Value2, IFish, ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_ehlers_fisher_transform.py` — 20 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/ehlers_fisher_transform -v
python3 strategies/ehlers_fisher_transform/run_backtest.py
```

## Verdict

BARELY POSITIVE, effectively breakeven: +$456.32 combined on
1,006 trades (Sharpe 0.23, MaxDD -22.1%, PF 1.01). HYPE carries
it (+$2,796.00, PF 1.16); BTC (-$1,432.55) and ETH (-$907.12)
both lose. Fees are $7,947.90 — the strategy trades ~5.6 times
a day per coin and the edge, if any, is eaten by churn. See
BACKTEST.md for the honest caveats. One window, three coins,
no walk-forward — do not read this as a validated edge.

Paper only, no live execution.
