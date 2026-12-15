# winner_trade_size_sensitivity — calibration (batch 66, pre-registered)

Question: does the pooled dow+hammer book scale linearly with
position size in the harness, or do equity-feedback/compounding
and the leverage cap bend the results? A capacity sanity check on
the backtest mechanics before anyone talks about sizing up.

Method: rerun both underlyings (haircut 9bp RT only; window t in
[1773525600000, 1797343200000)) at 0.5x, 1x (baseline) and 2x
position size by scaling ONLY RiskConfig.risk_frac (0.01 ->
0.005 / 0.02); max_leverage cap (3x) and everything else unchanged,
so the cap binds more often at 2x — a named source of deviation.
Sizing is equity-relative, so compounding feedback is the other
named source. Report per scale: trades, net, PF, expectancy,
expectancy per dollar of deployed base ($60k x scale), exit-order
maxDD in $ and as % of deployed base (invariant under linearity)
and % of fixed $60k (scales under linearity).

Gate (fixed before running): PASS only if 2x net is within 5% of
2x baseline net AND 2x PF is within 0.03 of baseline PF.
What this does NOT prove: market impact, book depth, fill quality
or funding at size — the harness has no order book. It proves
only harness-internal linearity. Paper only.
