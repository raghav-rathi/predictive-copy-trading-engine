# winner_equity_curve_correlation — backtest (batch 71)

Window t in [1773525600000, 1797775200000); bars BTC/ETH 6736,
HYPE 6734. Pooled haircut: 358 trades, net $10,113.48, gross
$12,718.08, fees $2,604.59, PF 1.56, expectancy $28.25, win
42.7%, Sharpe 2.60, maxDD -3.4%. Taker: net $9,495.76, PF 1.52.
(Dec 19->20 extension closed no new trades — identical print
to batch 70; re-run of registry winners, NOT new alpha.)

Haircut daily realised PnL, 275 calendar days (dow active 99,
hammer 96, both 36, union 159): full-sample Pearson +0.120
zero-filled calendar, +0.114 on batch 68's union-day method
(reproduces batch 68's +0.114), both-active +0.321. Cumulative
equity-curve Pearson +0.718 — reported only to show why it must
not be used: two up-trending in-sample curves correlate by
construction, it says nothing about daily co-movement.

Rolling 30d Pearson (246 windows, 0 NaN): median +0.094, mean
+0.125, p10 -0.167, p25 -0.043, p75 +0.225, p90 +0.659, min
-0.253, max +0.754. Share rho>0.5: 11.0%; share rho<0: 29.3%;
share |rho|<0.3: 86.6%. Taker near-identical (median +0.093,
share>0.5 11.0%).

Verdict: **FAIL**, narrowly — median leg passes easily
(0.094 <= 0.30), tail leg fails (11.0% > 10% of windows with
rho>0.5). Honest read: batch 68's +0.114 is a fair central
estimate (median rolling +0.094), so low correlation is the
typical state — but roughly one month in nine the books move
together at rho>0.5 (p90 +0.66), and overlapping windows mean
those arrive as one sustained regime, not scattered days.
Diversification holds typically, breaks episodically; do not
size as if +0.11 were a constant. Zero-filled inactive days
still flatter all of these numbers (both-active rho +0.32).
