# winner_pnl_concentration — backtest (batch 68)

Window t in [1773525600000, 1797516000000); bars BTC/ETH 6664,
HYPE 6662. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 16->17 extension closed 3 new dow trades for -$382.39
vs batch 67; re-run of registry winners, NOT new alpha.)

Haircut concentration: top-1 11.6% of net ($1,182.80), top-5
37.7%, top-10 63.0% ($6,404.71), top-20 103.4%, top-35 146.3%,
top-50 180.9%. Top 1% (4 trades) 32.2%, top 5% (18) 96.6%,
top 10% (36) 148.7%, top 25% (89) 240.4%. Trades to half net:
8; to full net: 19. Gini over 153 wins 0.458, HHI 0.0121,
effective wins 82.4. Net ex-top-5/10/20: +$6,342.30 /
+$3,768.67 / -$344.83. Taker: top-10 66.5%, to-half 7.

Verdict: **FAIL** — both gate legs miss by wide margins. Honest
read: this is the batch-62 leave-one-out result (top-10 59%)
worsening on the extended window, consistent with batch 67's
right-tail-carried distribution. The book is not 10 lucky
trades (ex-top-10 still +$3,769), but its headline net is a
19-trade phenomenon; any forward claim must survive that.
