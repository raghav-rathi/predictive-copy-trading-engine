# dow_hammer_allocation — backtest (batch 66)

Window t in [1773525600000, 1797343200000); BTC/ETH 6616 bars,
HYPE 6614. Pooled haircut book unchanged from batch 65 (354
trades, +$10,555.77, PF 1.60 — the extra day closed no trades).

Haircut grid (dow/hammer): 25/75 net $8,879.12 PF 1.59 maxDD
$1,491 (2.49%) net/maxDD 5.95; 50/50 net $10,555.77 PF 1.60
maxDD $2,057 (3.43%) net/maxDD 5.13; 75/25 net $12,232.42 PF
1.62 maxDD $2,623 (4.37%) net/maxDD 4.66; 100/0 net $13,909.07
PF 1.63 maxDD $3,189 net/maxDD 4.36; 0/100 net $7,202.47 PF
1.56 maxDD $1,778 net/maxDD 4.05. Inverse-vol (IN-SAMPLE,
dow_w=0.551): net $10,895.18 PF 1.61 maxDD $2,172 net/maxDD
5.02 — no improvement over 50/50 on the ratio. Taker grid same
shape (50/50 net $9,937.10, net/maxDD 4.71; 25/75 ratio 5.44).

Verdict: **FAIL** (honest). The only tilt clearing the +15%
net/maxDD bar is 25/75 (+16.0%), but it cuts net 15.9% — past
the pre-registered 10% limit. Tilting toward dow buys net at a
worse drawdown exchange rate; tilting toward hammer buys
drawdown relief at too high a net price. 50/50 stands. Linear
scaling assumption: no impact, no compounding change.
