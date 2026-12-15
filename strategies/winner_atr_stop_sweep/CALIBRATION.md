# winner_atr_stop_sweep — calibration (batch 66, pre-registered)

Question: both registry winners run the house-standard 2.0xATR
hard stop (3.0xATR chandelier trail, no target). Is 2.0x anywhere
near optimal for this book, or would a materially tighter/wider
hard stop have done better on the same signals?

Method: rerun dow+hammer exactly as winner_drawdown_anatomy
(cascade_filter_v2 configs, maker-haircut 9bp RT primary, taker
11bp sensitivity, window t in [1773525600000, 1797343200000)),
sweeping ONLY `stop_atr_mult` by scale factor {0.75, 1.0
(baseline), 1.25, 1.5, 2.0} of the 2.0 baseline (i.e. 1.5 / 2.0 /
2.5 / 3.0 / 4.0 xATR), applied to both underlyings identically.
Everything else identical: trail 3.0xATR, max holds, 1% risk,
3x leverage cap, warmups, signal frames. Note the sizing channel:
qty is risk_frac / stop distance, so a wider stop trades smaller
(until the leverage cap binds) and a tighter stop trades larger —
the sweep moves stop placement AND position size together, which
is how the book would actually run. Also note the trail can only
tighten the stop (max/min vs trail level), so at 4.0xATR initial
stop the 3.0xATR chandelier becomes the effective stop once
price moves favourably; that interaction is part of the cell.

Report per cell: trades / net / PF / expectancy / maxDD% per
underlying and pooled (haircut), pooled taker as sensitivity.

Caveat stated up front: this is an in-sample sweep over one
window. The best cell is selected after seeing all five, so its
margin is upward-biased (winner's curse; cf. batch 62
selection_correction, Bonferroni p=0.75). Even a PASS only earns
a forward-paper trial of the winning multiplier, never a silent
config change; a flat/negative sweep is evidence 2.0x is fine.

Gate (fixed before running, haircut model): PASS only if some
non-baseline scale factor beats baseline pooled net by >= 10%
AND baseline pooled PF by >= 0.05. Diagnostic only; the counted
print remains the baseline (1.0x) book.
