# winner_fee_share — backtest (batch 69)

Window t in [1773525600000, 1797602400000); bars BTC/ETH 6688,
HYPE 6686. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 17->18 extension closed no new winner trades; identical
counted print to batch 68 — re-run of registry winners, NOT new
alpha.)

Haircut: gross $12,774.67, fees $2,601.29, net $10,173.38.
Fees = 20.4% of gross, 8.9% of gross wins; retention 79.6%;
fee/trade $7.29; multiple 4.91x. Per underlying: dow fee/
grossWins 9.0% multiple 4.86x; hammer 8.7% / 5.01x. Taker:
fee/grossWins 10.9%, multiple 4.02x — passes there too.

Verdict: **PASS**. Fees are not this book's binding constraint
at either cost model — gross expectancy (~$35.80/trade) is
~5x the haircut fee. The fee story that killed batches 11-56
does not apply to a 357-trade, multi-day-hold book; selection
correction (batch 62) and forward OOS remain the objections.
