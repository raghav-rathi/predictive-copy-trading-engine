# winner_payoff_asymmetry — backtest (batch 69)

Window t in [1773525600000, 1797602400000); bars BTC/ETH 6688,
HYPE 6686. Pooled haircut: 357 trades, net $10,173.38, gross
$12,774.67, fees $2,601.29, PF 1.57, expectancy $28.50, win
42.9%, Sharpe 2.63, maxDD -3.4%. Taker: net $9,556.15, PF 1.53.
(The Dec 17->18 extension closed no new winner trades; identical
counted print to batch 68 — re-run of registry winners, NOT new
alpha.)

Haircut: avg win $183.55, avg loss $87.79, payoff 2.09.
Win rate 42.9% vs breakeven 32.4%, margin 10.5pp. Binary
Kelly f=0.155. dow payoff 2.04 margin 10.6pp; hammer 2.19 /
10.3pp. Taker payoff 2.04, margin 9.9pp.

Verdict: **PASS**. The book is a textbook payoff-asymmetry
system: lose small often, win ~2x. The 10.5pp margin above
breakeven is the cushion selection bias would have to eat.
Kelly 0.155 ignores tail shape (CVaR95 4.3x expectancy,
batch 64) — do not size off it.
