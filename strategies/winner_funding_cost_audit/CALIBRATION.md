# winner_funding_cost_audit — calibration (batch 66, pre-registered)

Question: every winner backtest runs with use_funding=False. What
would realized Hyperliquid funding during the actual holds have
cost (or paid) the pooled dow+hammer book? This audits that
assumption directly instead of assuming it away.

Method: pooled closed trades (haircut 9bp RT primary, taker 11bp
sensitivity; window t in [1773525600000, 1797343200000)). For each
trade, notional = entry_px x qty (both recorded by the harness),
funding PnL = -(sum of hourly funding_rate over bars in
[entry_t, exit_t)) x notional for longs, + for shorts (longs pay
when funding > 0; same sign convention as
strategies/backtest.funding_pnl_usd). Funding from local cache
data/funding/{coin}_1h.csv, bound to the same window. Coverage:
a trade has full coverage iff the number of funding bars found in
[entry_t, exit_t) equals (exit_t - entry_t)/1h. Report total net
funding, mean bp/trade (per-trade funding/notional x 1e4, signed,
averaged), notional-weighted bp, % of gross PnL, splits by
underlying/coin/side, worst trades, and funding-adjusted net/PF.

Gate (fixed before running, haircut): PASS (funding-off assumption
is safe) only if |net funding| < 10% of gross PnL AND
|mean bp/trade| < 2bp. Diagnostic only.
