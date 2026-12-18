# winner_payoff_asymmetry — Calibration (batch 69)

## Question
The book wins ~43% of trades yet is net-positive: the payoff
asymmetry carries it. How large is avg-win/avg-loss, how far
above the breakeven win rate does it sit, and what Kelly
fraction does the binary approximation imply?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) payoff ratio >= 1.8; (2) actual win rate -
breakeven win rate (1/(1+payoff)) >= 5 percentage points.
Fails closed with no wins or no losses.

## Method
Pooled closed trades: avg/median win and loss, payoff ratio,
breakeven vs actual win rate, margin, binary Kelly fraction
f = p - (1-p)/payoff, per-underlying split. Taker sensitivity
reported, gate on haircut only.

## Limitations
Binary Kelly ignores the loss/win size distributions (batch 64
tail risk: CVaR95 4.3x expectancy) — it is an upper bound on
sizing, never a recommendation. In-sample payoff is inflated
by winner selection.

Result: PASS — payoff 2.09 (gate >=1.8), win rate 42.9% vs breakeven 32.4% (margin 10.5pp, gate >=5pp), binary Kelly 0.155. Both underlyings similar (dow 2.04, hammer 2.19); Kelly is an upper bound, not sizing advice.
