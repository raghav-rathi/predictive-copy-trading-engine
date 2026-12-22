# carry_funding_drawdown (batch 73)

PASS — the basket's cumulative funding-income curve barely
draws down: max drawdown $32.35 gross (0.108% of $30k
notional) and $42.36 after a 2%/yr spot-drag sensitivity
(0.141%; gate <=1.0% / $300). Longest underwater stretch
427h gross, 600h (25 days) after drag, both in the weak
April–May stretch. Basket APR 7.34%, net +$1,706 gross /
+$1,241 after drag over 6,784 aligned hours, ending at its
peak (current drawdown $0).

Motivation: earlier carry units measured income level and
concentration; this measures the cash-buffer question — how
deep and how long negative-funding stretches push cumulative
income below its peak.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_drawdown/run_carry_funding_drawdown.py
python3 -m unittest discover -s strategies/carry_funding_drawdown -t .
```

Paper only, no network in tests or runner (local CSVs).
