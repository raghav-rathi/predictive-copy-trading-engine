# winner_information_ratio — Calibration (batch 78)

## Question
Does the pooled dow+hammer book beat a $10k BTC buy-and-hold benchmark on a risk-adjusted (information ratio) basis at daily frequency?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff IR >= 0.5. Fails closed if <30 pooled trades. Threshold fixed
before any batch-78 run of this unit; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_sprt_forward (cascade_filter_v2 configs, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798380000000) (2026-03-14T22:00Z to
2026-12-27T14:00Z excl.; BTC/ETH 6904 bars, HYPE 6902).
Daily pooled net PnL by UTC exit date, zero-filled over every UTC calendar day in the window. Benchmark daily PnL = BTC close-to-close daily return x $10,000 notional from the local candle cache (first window day: last close vs first bar open that day; later days: last close vs prior day last close). Excess = pooled - benchmark per day. IR = mean(excess)/sd(excess, ddof=1)*sqrt(365). Tracking error = sd(excess) daily (and x sqrt(365) annualized). Also correlation(pooled, benchmark) and beta = cov(pooled,benchmark)/var(benchmark). Taker sensitivity recomputes pooled daily PnL from the taker book; benchmark unchanged.
Diagnostic only, same trades; the counted print is the
dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted as independent capital.

## Limitations
Benchmark notional $10k is arbitrary vs the book's actual deployed capital (positions are ~$10k notional each but overlapping/flat much of the time), so IR scales with that choice — it compares shape, not an investable alternative allocation. Daily PnL is exit-date attributed (lumpy, zero-filled flat days), BTC-only benchmark ignores ETH/HYPE exposure, and in-sample selected winners (Bonferroni p~0.75, batch 62) flatter pooled PnL. Forward paper remains arbiter.

Result: PASS — IR 2.0375 >= 0.5 (excess $11,948.41, TE $387.66/day, corr -0.0826, beta -0.0971). See BACKTEST.md.
