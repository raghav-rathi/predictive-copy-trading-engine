# winner_funding_cost_audit (batch 66)

Realized Hyperliquid funding during the pooled winners' actual
holds, audited ex post from data/funding/{coin}_1h.csv
(notional = entry_px x qty; longs pay when funding > 0).

Verdict: **PASS** — net funding -$101.05 on 354 trades
(-0.34bp/trade, -0.77% of gross; coverage 354/354 trades,
5721/5721 bars). Funding-adjusted net $10,454.73, PF 1.59.
Hammer pays (-$116.45), dow collects (+$15.40). The
funding-off backtest assumption is safe here.
See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_funding_cost_audit/run_winner_funding_cost_audit.py
python3 -m unittest discover -s strategies/winner_funding_cost_audit -t .
```

Paper only, no network in tests or runner (local CSVs).
