# winner_rolling_expectancy — calibration (batch 67, pre-registered)

Question: does the pooled dow+hammer expectancy persist through
the sample in trade time, or did it decay / live in one early
stretch that the full-sample average hides?

Method: pooled closed trades from day_of_week_effect + hammer on
BTC/ETH/HYPE 1h, window t in [1773525600000, 1797429600000)
(2026-03-14 22:00 UTC to 2026-12-16 14:00 UTC exclusive),
cascade_filter_v2 risk configs verbatim, use_funding=False.
Cost models: maker-haircut 9bp round trip primary (maker
0.015%/side + 0.03% adverse-selection haircut/side), taker 11bp
round trip sensitivity (0.045%/side + 0.01% slippage/side).
Sort pooled trades by exit_t (ties: entry_t, underlying, coin),
then rolling windows of 60 trades stepping 10 trades; the final
partial window (<60 trades) is dropped, so the last window may
end before the final trade. Per window: expectancy, PF, net
(plus win%, gross, fees). Report fraction of windows with
positive expectancy, first vs last window, and the longest run
of consecutive non-positive-expectancy windows. Windows overlap
by 50/60 trades — diagnostic only, never independent capital.

Gate (fixed before running, haircut): PASS only if >=80% of
windows have positive expectancy AND the final window's
expectancy > 0. Fewer than 60 pooled trades fails closed.
Taker is sensitivity only, never the gate.

Limitations: overlapping windows are heavily autocorrelated —
the positive fraction overstates independent evidence and a
single bad stretch poisons up to 6 consecutive windows; 60
trades/window smooths over shorter drawdowns; trade-time
windows mix calendar regimes unevenly when trade frequency
varies; in-sample only, selection/Bonferroni caveats from
earlier batches stand. Paper only.
