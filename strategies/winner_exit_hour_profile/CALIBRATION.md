# winner_exit_hour_profile — Calibration (batch 78)

## Question
Is pooled dow+hammer net PnL concentrated in particular UTC exit hours, or spread across the day?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff max single-hour share of pooled net <= 25% AND at least 12 of 24 hours net-positive. Fails closed if <30 pooled trades. Threshold fixed
before any batch-78 run of this unit; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_sprt_forward (cascade_filter_v2 configs, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798380000000) (2026-03-14T22:00Z to
2026-12-27T14:00Z excl.; BTC/ETH 6904 bars, HYPE 6902).
Pooled net PnL grouped by UTC hour of exit_t (0-23, all hours reported incl. empty): trades, net, expectancy, win rate per hour. Headline: max single-hour share of pooled net (max hour net / pooled net) and count of net-positive hours. Entry-hour profile computed identically as sensitivity (batch 65 found 00Z entry = 79.3% of net). Taker sensitivity recomputes from the taker book.
Diagnostic only, same trades; the counted print is the
dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted as independent capital.

## Limitations
Exit hour is largely mechanical (signal/time exits on 1h bars; dow exits cluster by construction), so concentration may reflect design, not alpha timing. Shares are unstable when pooled net is small relative to hourly nets and can exceed 100%/go negative. In-sample selected winners; forward paper remains arbiter.

Result: FAIL — max exit-hour share 114.4% > 25% and 11/24 positive hours < 12. See BACKTEST.md.
