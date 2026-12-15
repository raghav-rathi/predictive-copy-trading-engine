# winner_trade_size_sensitivity — backtest (batch 66)

Haircut 9bp RT, risk_frac scaled only (0.005/0.01/0.02), 3x
leverage cap unchanged. Trade count identical (354) at every
scale — size does not change signals or exits.

0.5x: net $5,112.45 PF 1.614 exp $14.44 maxDD $984 (3.28% of
deployed $30k), mean notional $3,872. 1x: net $10,555.77 PF
1.602 exp $29.82 maxDD $2,057 (3.43% of $60k), mean notional
$8,124. 2x: net $22,457.02 PF 1.586 exp $63.44 maxDD $4,565
(3.80% of deployed $120k; 7.61% of fixed $60k), mean notional
$17,377.

Deviations from linearity: 0.5x net -3.13%, 2x net **+6.37%**
vs 2x baseline; PF deviations +0.012 / -0.016. The book is
SUPERlinear: equity-relative sizing compounds a net-positive
book (mean notional grows 2.14x at 2x risk, not 2.00x), and
the unchanged leverage cap does not bind enough to offset it.
maxDD% of deployed base drifts up with size (3.28 -> 3.43 ->
3.80%) for the same reason.

Verdict: **FAIL** (honest, pre-registered gate): 2x net
deviation +6.37% exceeds the 5% linearity band (PF deviation
-0.016 is inside 0.03). Direction matters: the failure is
favorable compounding, not capacity decay — but it means
backtest net does NOT scale linearly with size and must not be
extrapolated as if it did. Proves harness-internal behavior
only; says nothing about market impact or book depth at size.
