# winner_take_profit_overlay — backtest (batch 66)

Window t in [1773525600000, 1797343200000), bars BTC/ETH 6616,
HYPE 6614. Baseline (haircut): 354 trades, net +$10,555.77,
gross +$13,144.22, fees $2,588.44, PF 1.60, exp $29.82,
win 43.2% (dow 234 +$6,954.54 PF 1.63; hammer 120 +$3,601.24
PF 1.56). Taker baseline +$9,937.10 PF 1.56.

Overlay cells (haircut; taker same shape, ~$590 lower):

| TP | net | delta | PF | exp | win% | altered | winners trunc. | losers rescued |
|----|-----|-------|----|-----|------|---------|----------------|----------------|
| 50bp | +$2,275.37 | -$8,280.40 | 1.32 | $6.43 | 82.5 | 292 | 136 | 139 |
| 75bp | +$2,266.86 | -$8,288.91 | 1.21 | $6.40 | 72.9 | 258 | 126 | 105 |
| 100bp | +$3,529.96 | -$7,025.81 | 1.28 | $9.97 | 66.9 | 235 | 110 | 84 |
| 150bp | +$4,478.82 | -$6,076.95 | 1.29 | $12.65 | 56.5 | 194 | 91 | 47 |

Gate (best cell net +5% AND PF +0.05 AND >=50 altered): FAIL —
best cell is 150bp at 42% of baseline net, PF 1.29 vs 1.60
needed 1.65. Losers-improved-still-red = 0 in every cell (a TP
fill at >=50bp always covers the ~9bp fees, so rescued losers
flip fully green; it still doesn't matter).

Interpretation: the 70.2%-of-losers-were-+50bp stat is real but
not actionable via fixed TP — the same excursion distribution
means most winners also pass +50bp on their way to several
hundred bp, and truncating them costs ~$8.3k against ~139
rescues. Exit-side conclusion: let winners run (trail/signal
exits) is the right shape for this book; capture-ratio
pessimism from batch 64 does not imply a TP fix. Caveats per
CALIBRATION.md (fixed trade set, no slot-reuse/compounding,
fees as originally charged, exit-bar TP = not filled).
