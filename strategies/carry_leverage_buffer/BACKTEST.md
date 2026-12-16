# carry_leverage_buffer — backtest (batch 67)

Window t in [1773525600000, 1797429600000),
2026-03-14T22:00Z to 2026-12-16T14:00Z exclusive, 6,640h.
Long spot / short perp, $10k notional per coin. Worst 7d
adverse move is close-to-close over exactly 168h
(6,472 pairs BTC/ETH, 6,470 HYPE — 2 candle hours missing);
intraperiod high sensitivity alongside. Liquidation
distance approx 1/leverage - 0.5% maintenance buffer.
Funding APR: 11bp maker round trip once, spot-drag
scenarios, headline net at 2% drag (upper bound — spot
basis unmodelled).

## Worst 7-day adverse move and buffers

| Coin | Worst 7d rise | When (UTC) | High-based sensitivity | Liq. distance 1x/2x/3x | Distance/worst at 2x | Margin consumed at 2x | Required margin (<50% consumed) | Max leverage for that |
|---|---|---|---|---|---|---|---|---|
| BTC | +26.06% (62,921 -> 79,317) | 2026-08-14T08:00Z .. 2026-08-21T08:00Z | +27.12% | 99.5% / 49.5% / 32.8% | 1.90 | 52.1% | 52.1% of notional ($5,212/$10k) | 1.92x |
| ETH | +34.33% (1,881.4 -> 2,527.3) | 2026-08-15T00:00Z .. 2026-08-22T00:00Z | +36.04% | 99.5% / 49.5% / 32.8% | 1.44 | 68.7% | 68.7% of notional ($6,866/$10k) | 1.46x |
| HYPE | +50.17% (38.969 -> 58.518) | 2026-05-14T08:00Z .. 2026-05-21T08:00Z | +53.47% | 99.5% / 49.5% / 32.8% | 0.99 | 100.3% | 100.3% of notional ($10,033/$10k) | 1.00x |

Survival at the observed worst: BTC survives at all three
leverages (3x distance 32.8% > 26.06%, consuming 78.2% of
margin); ETH liquidates at 3x (32.8% < 34.33%); HYPE
liquidates at 2x and 3x — its worst week (+50.17%
close-to-close, +53.47% intraperiod) exceeds the entire
49.5% 2x liquidation distance.

## Funding earned vs buffer

| Coin | Gross APR | Net APR @2% drag | Return on margin at 2x | Return on total capital at 2x | Years of net funding to cover required margin |
|---|---|---|---|---|---|
| BTC | 6.12% | 3.97% | 7.94% | 2.65% | 13.1 |
| ETH | 6.10% | 3.96% | 7.92% | 2.64% | 17.3 |
| HYPE | 9.70% | 7.55% | 15.11% | 5.04% | 13.3 |

## Gate

Pre-registered: at 2x, liquidation distance (49.5%) >
2x worst observed 7-day adverse move for all 3 coins.
**FAIL** — 0 of 3 coins pass (distance/worst: BTC 1.90,
ETH 1.44, HYPE 0.99; gate needs > 2.00). BTC misses
narrowly; HYPE misses by half and would have liquidated
outright at 2x in May.

Honest reading: the ledger's "<=2x with a wide buffer" is
not wide enough as stated. At 2x, the worst week in this
window consumes 52-100% of margin — before intraperiod
spikes, which are worse — so a carry book that cannot top
up margin intraday from the spot side needs leverage
closer to the "max leverage" column (BTC ~1.9x, ETH
~1.5x, HYPE ~1.0x, i.e. fully margined) to keep the worst
observed week under half the margin. And the observed
maximum is a floor on the tail, not a bound: the next
rally can be bigger. The compensation for posting that
buffer is thin — net funding at 2% drag is 3.96-7.55% on
notional, 2.64-5.04% on total capital at 2x, and 13-17
years of it to earn back the required margin buffer.
Carry leverage is a liquidity-management problem with a
single-digit yield, not a yield multiplier.
