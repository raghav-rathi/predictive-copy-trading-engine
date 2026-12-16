# winner_rolling_expectancy — backtest (batch 67)

Window t in [1773525600000, 1797429600000); bars BTC/ETH 6640,
HYPE 6638. Pooled haircut: 354 trades, net $10,555.77, gross
$13,144.22, fees $2,588.44, PF 1.60, expectancy $29.82, win
43.2%, Sharpe 2.73, maxDD -3.4%. Taker: net $9,937.10, PF 1.56.
(No new closed trades vs the batch-66 window despite the extra
day of bars; pooled totals are unchanged.)

Haircut rolling windows (60 trades, step 10, exit-time order):
30 windows, 27 positive (90.0%). First window (trades 0–59,
exits 2026-03-19→2026-05-01) expectancy $67.31, PF 3.30, net
$4,038.38. Last window (trades 290–349, exits
2026-10-23→2026-12-11; final 4 pooled trades fall in the
dropped partial tail) expectancy $33.22, PF 1.62, net
$1,992.99. Negative windows: #4 (-$3.46/trade), #5
(-$10.95/trade, the minimum; exits 2026-04-27→2026-06-11),
#7 (-$1.18/trade) — longest negative run 2 windows. Max window
#1 at $68.79/trade. Taker: also 27/30 positive, first $65.88,
last $31.37, longest negative run 2.

Verdict: **PASS** — 90% of windows positive (>= 80% gate) and
final-window expectancy $33.22 > 0. Honest read: expectancy
persisted but roughly halved from the opening windows
($67–69/trade) to the final one ($33.22), with a genuine
negative patch in windows 4–7 (the May/Jul soft stretch) and
a thin mid-sample trough (windows 14–17, $7–10/trade).
Overlapping windows flatter the 90% — it is ~6 independent
60-trade blocks, not 30. No decay to zero, no free pass.
