# winner_risk_adjusted_daily — Calibration (batch 69)

## Question
Sharpe (2.63 in batch 68) treats upside and downside vol
symmetrically on a right-tail-carried book. What do downside-
only measures say — Sortino, Calmar, Ulcer — on daily realised
PnL over the $60k pooled base?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) annualised Sortino (daily, downside dev,
sqrt(365)) >= 1.0; (2) Calmar (annualised return on $60k /
max drawdown fraction) >= 1.0. Fails closed if net <= 0.

## Method
Bucket pooled closed trades by UTC exit date (zero-filled
calendar days across the window span of exits); daily return =
daily net / $60k; Sortino vs 0 target; equity path max DD;
Ulcer index (RMS drawdown %); best/worst day. Taker sensitivity
reported, gate on haircut only.

## Limitations
Realised-exit daily PnL understates intraday MTM drawdown
(batch 65 caveat); zero-filled idle days flatter vol measures;
annualisation over a ~9-month in-sample window is descriptive.

Result: PASS but flattering — Sortino 6.03, Calmar 7.16 on zero-filled realised-exit days; gates (>=1) were far too lax for this construction. Report the numbers, discount them: idle days and exit-date bucketing inflate both.
