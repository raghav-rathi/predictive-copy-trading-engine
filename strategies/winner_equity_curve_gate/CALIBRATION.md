# winner_equity_curve_gate — calibration (batch 66, pre-registered)

Question: does a causal equity-curve filter — stop taking the
winners' entries while their recent realized form is negative —
improve per-trade expectancy without throwing away most of the
net? This is the classic "trade the strategy only when its own
equity curve is rising" overlay, tested without lookahead.

Method: pooled closed trades rerun exactly as
winner_drawdown_anatomy (cascade_filter_v2 configs verbatim;
haircut 9bp RT primary, taker 11bp sensitivity), window
t in [1773525600000, 1797343200000). Trades processed in entry
order. At each entry, trailing realized net = sum of net_pnl of
the last 20 candidate trades CLOSED before that entry
(exit_t <= entry_t; the engine processes same-bar exits before
entries), from a shadow book of ALL candidate trades whether
taken or skipped — shadow tracking is required live (signals
and their hypothetical outcomes are observable in real time),
and a taken-only pool is absorbing (once gated off, no new
realized trades ever reopen the gate; reported as sensitivity
to expose exactly that lockout). Gate inactive until >= 20
candidate trades have closed. Primary rule: skip entry if
trailing-20 realized net < 0. Sensitivities: trailing 10 and 30
(same >= 20-closed minimum, window = last min(N, available)).
Compare gated vs ungated: trades taken/skipped, net, PF,
expectancy, win rate, trade-level max DD (exit-order cumulative
on the $60k base), net retention, skipped-trade net/expectancy.

Caveats stated up front: (1) dow clustering — 3 coins enter on
the same signal at the same timestamp and get the same gate
decision; effective independent bets are fewer than trade
count, and the trailing pool contains correlated closes.
(2) Diagnostic partition, not a re-simulation: skipped trades
do not resize later trades (per-sub-book compounding is from
the ungated run). (3) One in-sample window; a filter tuned on
the same trades it gates is guilty until forward paper proves
otherwise.

Gate (fixed before running, haircut, primary trailing-20
shadow rule): PASS only if gated expectancy > ungated
expectancy AND gated net retains >= 50% of ungated net
(fails closed if ungated net <= 0). Sensitivities not gated.
