# winner_exit_reason — calibration (batch 65, pre-registered)

Question: which exit mechanism actually harvests the pooled
book's net — signal, target, stop, or max-hold? Batch 63's exit
ablation showed the hard stop subtracts in-sample and the
chandelier is load-bearing for hammer only; this partitions the
same trades by their realized exit_reason to see where net is
booked, per slug as well as pooled.

Method: pooled book as usual (haircut 9bp primary); partition by
exit_reason (stop/target/max_hold/signal as emitted by
strategies/backtest.py); per (slug, reason) cells reported.

Gate (fixed before running): PASS only if no single reason
contributes > 70% of pooled net AND >= 2 reasons with >= 20
trades are net-positive. Diagnostic only — a reason slice is
not a strategy (removing an exit changes the book; batch 63).
