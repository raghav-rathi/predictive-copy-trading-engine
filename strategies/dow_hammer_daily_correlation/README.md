# dow_hammer_daily_correlation (batch 68)

Daily realised-PnL correlation between the dow and hammer
books (exit-date UTC, zero-filled union calendar), plus pooled
diversification ratio. Diagnostic on the same pooled trades.

Verdict: **PASS** — Pearson rho +0.114 (gate |rho| <= 0.30) over
158 calendar days with 36 both-active days (gate >=30);
Spearman -0.029; diversification ratio 1.31. Caveat: on
both-active days only, Pearson rises to +0.321 — when both
books realise, they lean the same way; the diversification is
mostly calendar non-overlap, not hedging. See BACKTEST.md.

```bash
python3 strategies/dow_hammer_daily_correlation/run_dow_hammer_daily_correlation.py
python3 -m unittest discover -s strategies/dow_hammer_daily_correlation -t .
```

Paper only, no network in tests or runner (local CSVs).
