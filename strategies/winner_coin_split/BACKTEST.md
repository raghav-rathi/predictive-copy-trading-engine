# Winner coin split — backtest (batch 63, real cache numbers)

Window [1773525600000, 1797084000000): 2026-03-14 22:00 →
2026-12-12 14:00 UTC excl. (BTC/ETH 6,544 bars, HYPE 6,542).
Primary cost model maker-haircut 9bp RT; taker 11bp sensitivity.
Pooled book cross-checks batch 62's counted print exactly:
351 trades, net +$10,853.60, PF 1.63 (Sharpe 2.83, maxDD −3.4%) —
the extra day added no new closed trades. dow: 231 trades,
+$7,252.36, PF 1.67. hammer: 120 trades, +$3,601.24, PF 1.56.

## Per coin (haircut; both underlyings pooled)

| coin | trades | win% | gross $ | fees $ | net $ | PF | expectancy $ |
|---|---|---|---|---|---|---|---|
| BTC | 114 | 39.5 | +3,058.40 | 1,063.78 | **+1,994.62** | 1.34 | +17.50 |
| ETH | 118 | 50.0 | +7,391.68 | 972.33 | **+6,419.35** | 2.16 | +54.40 |
| HYPE | 119 | 41.2 | +2,968.85 | 529.22 | **+2,439.63** | 1.42 | +20.50 |

Per-coin nets sum to the pooled +$10,853.60 (partition checked
in-run, exact). ETH = 59% of net on 34% of trades.

## Per (slug, coin) cell (haircut)

| cell | trades | net $ | PF | expectancy $ |
|---|---|---|---|---|
| dow\|BTC | 77 | +1,739.96 | 1.47 | +22.60 |
| dow\|ETH | 77 | +3,724.03 | 2.12 | +48.36 |
| dow\|HYPE | 77 | +1,788.37 | 1.47 | +23.23 |
| hammer\|BTC | 37 | +254.66 | 1.12 | +6.88 |
| hammer\|ETH | 41 | +2,695.32 | 2.20 | +65.74 |
| hammer\|HYPE | 42 | +651.25 | 1.32 | +15.51 |

All 6 cells net-positive. dow is genuinely spread (ETH 51% of
its net, other two near-equal); hammer is ETH-carried
(hammer|ETH = 75% of hammer net; hammer|BTC PF 1.12 is thin).

## Leave-one-coin-out (haircut)

| book | trades | net $ | PF | expectancy $ |
|---|---|---|---|---|
| excl BTC | 237 | +8,858.98 | 1.78 | +37.38 |
| excl ETH | 233 | +4,434.25 | 1.38 | +19.03 |
| excl HYPE | 232 | +8,413.97 | 1.74 | +36.27 |

Removing ETH cuts net by 59% and expectancy by 39% — the book
survives without ETH, but it is a much weaker book.

## Taker sensitivity (11bp RT)

Same signs everywhere: pooled +$10,236.80 (PF 1.59); coins BTC
+$1,743.86 / ETH +$6,176.36 / HYPE +$2,316.59; LOCO excl-ETH
+$4,060.44 is the weakest. Cost model does not change the read.

## Verdict

Gate **PASS**: 3/3 coins net-positive and every LOCO book
positive — the pooled edge is not a single-coin artifact in
sign. Honest qualifier: magnitude is ETH-concentrated (59% of
net; hammer especially), coins are correlated, and this is an
in-sample diagnostic on selection-biased winners. It clears the
"one coin in a costume" failure mode; it does not confirm edge.
Forward paper remains the arbiter.
