# winner_entry_hour — backtest (batch 65)

Blocks (haircut): 00-05Z 269tr +$8,367.66 PF 1.64; 06-11Z 25tr
+$1,539.11 PF 2.46; 12-17Z 37tr +$716.67 PF 1.34; 18-23Z 23tr
-$67.67 PF 0.94. Taker: same shape, pooled +$9,937.10 PF 1.56.

Gate FAIL on both legs (>=3 positive 30+ blocks; max share
79.3% > 60%). Honest read: the test mostly re-discovers dow's
midnight-UTC entry rule — breadth across sessions was never
available to this book, which is itself the finding: dow is a
calendar bet timestamped 00:00Z, not a session strategy.
