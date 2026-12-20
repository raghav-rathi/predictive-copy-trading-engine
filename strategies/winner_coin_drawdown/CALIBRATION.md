# winner_coin_drawdown — Calibration (batch 71)

## Question
Pooled maxDD (batch 65: $2,057, 3.43% of $60k, recovery 5.13)
averages three coins. Per coin (BTC/ETH/HYPE, dow+hammer pooled
within coin): what are realised-equity maxDD $, recovery factor,
and underwater share — is one coin carrying the path risk?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff EVERY coin has net > $0 AND maxDD <= 50% of that
coin's own net (maxDD/net <= 0.50). Fails closed if any coin
has no trades. Rationale: a coin whose worst peak-to-trough
realised loss eats over half its total window profit is not
carrying its share of the book, whatever pooled DD says.

## Method
Same pooled closed trades as batch 70 (window extended 1 day).
Per coin and pooled: sort by exit_t, cumulative net equity from
$0, running peak, drawdown series. maxDD $ and as % of $20k
coin capital (2 books x $10k; pooled $60k), peak/trough exit
times, recovery factor net/maxDD, underwater share = fraction
of exit events with equity below prior peak, longest underwater
stretch in days (peak exit time to first exit back at/above
peak, or window end if unrecovered), trades/net/expectancy/PF.
Taker sensitivity, gate on haircut.

## Limitations
Realised (exit-event) equity only — intra-trade mark-to-market
DD is deeper (batch 65 bar-level maxDD -3.4% pooled). Coins are
not independent books here (shared underlyings, correlated
majors). In-sample registry winners; selection caveat inherited.

Result: FAIL — BTC maxDD $1,480.88 = 0.84x its $1,766.57 net (gate 0.50x); ETH 0.15x and HYPE 0.31x pass. Taker BTC ratio 1.05x.
