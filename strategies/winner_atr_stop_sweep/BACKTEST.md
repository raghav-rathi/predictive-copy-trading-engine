# winner_atr_stop_sweep — backtest (batch 66)

Window t in [1773525600000, 1797343200000), bars BTC/ETH 6616,
HYPE 6614. Haircut pooled (taker pooled net in last column):

| scale | stop | trades | net | PF | exp | maxDD | taker net |
|-------|------|--------|-----|----|-----|-------|-----------|
| 0.75x | 1.50ATR | 359 | +$10,942.25 | 1.48 | $30.48 | -4.0% | +$10,111.76 |
| 1.0x | 2.00ATR | 354 | +$10,555.77 | 1.60 | $29.82 | -3.4% | +$9,937.10 |
| 1.25x | 2.50ATR | 353 | +$9,492.73 | 1.69 | $26.89 | -2.7% | +$9,006.68 |
| 1.5x | 3.00ATR | 353 | +$7,644.85 | 1.67 | $21.66 | -2.2% | +$7,250.73 |
| 2.0x | 4.00ATR | 353 | +$5,653.96 | 1.67 | $16.02 | -1.6% | +$5,367.51 |

Per underlying (haircut net / PF): dow 0.75x +$6,978.74/1.48,
1.0x +$6,954.54/1.63, 1.25x +$6,056.32/1.71, 1.5x +$4,811.80/1.68,
2.0x +$3,542.31/1.67 (234 trades in every cell — dow exits are
clock/signal-driven, stop rarely binds). Hammer 0.75x
+$3,963.50/1.49 (125 trades), 1.0x +$3,601.24/1.56 (120),
1.25x +$3,436.41/1.66 (119), 1.5x +$2,833.05/1.66,
2.0x +$2,111.64/1.66.

Gate (some non-baseline cell net +10% AND PF +0.05): FAIL —
best non-baseline net is 0.75x at +3.7% with PF down 0.12;
cells that clear PF +0.05 (1.25x+) lose 10-46% of net. The
trade-off is the sizing channel: wider stop = smaller qty at
fixed 1% risk, so PF/maxDD improve while dollar net shrinks.
2.0xATR is not leaving obvious money on the table in either
direction. In-sample selection caveat stands (CALIBRATION.md):
even the 0.75x +3.7% is an upper bound, not an expectation.
No config change.
