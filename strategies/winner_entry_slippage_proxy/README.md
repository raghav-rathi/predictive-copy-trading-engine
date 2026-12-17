# winner_entry_slippage_proxy (batch 68)

Signed next-bar-open move vs entry-bar close for every pooled
trade (bp, positive = adverse), testing the 3bp/side haircut
budget. Diagnostic only.

Verdict: **PASS, but near-tautological** — mean adverse +0.01bp,
median 0.0bp, p90 0.52bp, p99 2.37bp, only 0.56% of trades
>3bp. Hyperliquid 1h opens sit essentially on the prior close,
so this proxy mostly proves bar continuity, not fill quality.
The binding fill evidence remains batch 64's maker simulation
and the strict-fill forward book. See BACKTEST.md.

```bash
python3 strategies/winner_entry_slippage_proxy/run_winner_entry_slippage_proxy.py
python3 -m unittest discover -s strategies/winner_entry_slippage_proxy -t .
```

Paper only, no network in tests or runner (local CSVs).
