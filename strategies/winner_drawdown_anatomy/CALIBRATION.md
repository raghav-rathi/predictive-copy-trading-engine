# winner_drawdown_anatomy — calibration (batch 65, pre-registered)

Question: what does the pooled book's drawdown path actually look
like at trade level — depth, duration underwater, recovery — as
opposed to the single bar-level maxDD% in combine_results? Tail
risk (batch 64) failed on CVaR; this checks path risk, which is
what a paper book (and its operator) has to sit through.

Method: pooled closed trades sorted by exit_t; cumulative net on
a $60k base (6 sub-books x $10k, matching combine_results sizing);
running peak, drawdown episodes (peak -> trough -> recovery),
longest underwater stretch in days, recovery factor.

Caveat stated up front: exit-time ordering understates intra-trade
mark-to-market drawdown; this is realized-path anatomy, not MTM.

Gate (fixed before running): PASS only if trade-level max DD
< 10% of base AND recovery factor > 2 AND longest underwater
< 60 days. Diagnostic only.
