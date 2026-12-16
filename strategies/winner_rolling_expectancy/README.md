# winner_rolling_expectancy (batch 67)

Rolling 60-trade windows (step 10, exit-time order) over the
pooled dow+hammer closed trades: per-window expectancy/PF/net,
fraction positive, first vs last, longest negative run.
Diagnostic only — windows overlap by 50/60 trades.

Verdict: **PASS** — 27/30 windows positive (90% vs 80% gate),
final window expectancy $33.22/trade > 0 (pooled haircut
354 trades, net $10,555.77, PF 1.60; taker same 27/30, final
$31.37). First window $67.31/trade, so expectancy roughly
halved; negative windows #4/#5/#7, longest negative run 2.
See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_rolling_expectancy/run_winner_rolling_expectancy.py
python3 -m unittest discover -s strategies/winner_rolling_expectancy -t .
```

Paper only, no network in tests or runner (local CSVs).
