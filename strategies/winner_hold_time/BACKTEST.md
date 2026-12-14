# winner_hold_time — backtest (batch 65)

Pooled haircut: 354 trades, net +$10,555.77, gross +$13,144.22,
fees $2,588.44, PF 1.60, win 43.2%, exp $29.82, Sharpe 2.74,
maxDD -3.4%. Taker sensitivity: +$9,937.10, PF 1.56.

Hold: median 14.0h, mean 16.2h, p10 3h, p90 30h. Buckets
(haircut): <=4h 69tr -$5,174.32 PF 0.13; 5-12h 93tr -$4,347.80
PF 0.40; 13-24h 148tr +$13,251.53 PF 4.82; 25-72h 39tr
+$5,247.04 PF 7.65; >72h 5tr +$1,579.32. Per slug median hold:
dow 13.5h, hammer 14.5h (mean 22.1h).

Read: expectancy is monotone in realized hold — but hold is
known only ex post (winners are held by trailing exits), so
this is anatomy, not a filter. It does confirm the book is not
a sub-hour latency trade.
