# winner_entry_slippage_proxy — backtest (batch 68)

Window t in [1773525600000, 1797516000000); bars BTC/ETH 6664,
HYPE 6662. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 16->17 extension closed 3 new dow trades for -$382.39
vs batch 67; re-run of registry winners, NOT new alpha.)

Haircut book, 357/357 trades with a next bar: mean adverse
+0.010bp, median 0.0bp, p90 0.52bp, p99 2.37bp, share >3bp
0.56% (2 trades), >9bp 0%. By underlying: dow mean +0.005bp
p90 0.52bp (n=237); hammer +0.021bp p90 0.51bp (n=120). By
coin: BTC -0.003bp, ETH +0.121bp, HYPE -0.086bp (p90 1.02bp,
widest). Taker book identical (same entries).

Verdict: **PASS** on both gate legs by two orders of magnitude
— and that is the tell: HL candle opens equal the prior close
to within ~1bp at p90, so next-open slippage is mechanically
~0. This validates nothing about maker queue fills or
adverse selection intrabar; it only rules out gap-at-the-hour
entry risk. Do not cite it as haircut validation.
