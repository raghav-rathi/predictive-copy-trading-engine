# carry_coin_concentration — backtest (batch 66)

Funding window t in [1773525600000, 1797343200000),
2026-03-14T22:00Z to 2026-12-15T14:00Z exclusive, 6,616h
(cache rows before the window excluded; 6,616/6,616 hours
present per coin). Always-on short perp + long spot, $10k
notional per coin, 11bp maker round trip once, spot-drag
scenarios. **Upper bound**: realised spot basis PnL, maker
non-fill, ADL, downtime unmodelled; APR on notional, not on
spot+margin total capital.

## Per coin (per $10k)

| Coin | Gross $ | Gross APR | Net APR @2% drag | Net APR @5% drag | Income share | Negative-funding share |
|---|---|---|---|---|---|---|
| BTC | 463.05 | 6.13% | 3.99% | 0.99% | 28.0% | 18.1% |
| ETH | 459.93 | 6.09% | 3.94% | 0.94% | 27.8% | 17.7% |
| HYPE | 732.82 | 9.70% | 7.56% | 4.56% | 44.3% | 9.9% |
| Basket (equal-wt) | 551.93 | 7.31% | 5.16% | 2.16% | — | 9.4% |

## Leave-one-coin-out baskets (equal-weight remaining two)

| Basket | Gross APR | Net APR @2% drag | Net APR @5% drag |
|---|---|---|---|
| excl BTC (ETH+HYPE) | 7.90% | 5.75% | 2.75% |
| excl ETH (BTC+HYPE) | 7.92% | 5.77% | 2.77% |
| excl HYPE (BTC+ETH) | 6.11% | 3.96% | 0.96% |

## Gate

Pre-registered: every LOCO basket > 0% net APR after 2%
drag AND no coin > 60% of gross funding income. **PASS**:
worst LOCO 3.96% (excl HYPE) > 0; max income share 44.3%
(HYPE) <= 60%.

Honest reading: HYPE is the best coin (44% of income, half
the negative-funding share) but not load-bearing at 2% drag —
BTC+ETH alone still clear 3.96%. The fragility is the drag,
not the coin mix: at 5% spot drag the excl-HYPE basket is
0.96% on notional (~0.5% on total capital at 1x), and even
the full basket is 2.16%. Concentration risk is second-order
behind spot-leg cost and basis risk (batch 62).
