# Arnaud Legoux Moving Average Trend — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 1044 | 26.2% | -8156.76 | -6.49 | -83.7% | -7.81 | 0.58 |
| ETH | 1032 | 29.2% | -6109.37 | -3.39 | -64.7% | -5.92 | 0.71 |
| HYPE | 990 | 32.2% | -5420.59 | -3.29 | -54.6% | -5.48 | 0.77 |
| **Combined** | **3066** | **29.2%** | **-19686.72** | **-5.49** | **-66.4%** | **-6.42** | **0.69** |

Total fees: $13,405.54.
Combined start equity: $30,000.00, end equity: $10,392.90.

Exit mix: BTC signal 681 / stop 363; ETH signal 671 / stop 361;
HYPE signal 672 / stop 318 — 2,024 signal exits vs 1,042 stop
exits overall. Two-thirds of all trades die on the slope flip.

## Long / short split

| Side | Entries signalled | Trades | Net $ |
|---|---|---|---|
| Long | 2042 (BTC 682, ETH 699, HYPE 661) | 1529 | -9975.63 |
| Short | 2036 (BTC 692, ETH 672, HYPE 672) | 1537 | -9711.09 |

Both sides lose almost equally — there is no directional bias
to salvage. Entries signalled (4,078) exceed trades (3,066)
because the harness takes one position at a time and ignores
entries that fire while a position is open.

## Verdict

CLEAR LOSER — the worst net result in batch 56 and the highest
trade count (3,066). −$19,687 combined (Sharpe −5.49, MaxDD
−66.4%, PF 0.69): the account loses two-thirds of its value.
ALMA's Gaussian window is centred near the newest bars, so its
slope flips even more readily than HMA's — 3,066 trades at
29.2% win rate, with $13,406 of fees doing most of the damage.
The BTC leg alone loses $8,157 with MaxDD −83.7%. Slowing the
window to 12 bars (CALIBRATION.md) saves only $773, so the
failure is structural, not a period choice: a slope-flip exit
on a fast average at 1h is a churn machine, and price above a
rising ALMA has no follow-through on this window. Same
conclusion as hma_trend, worse.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- Fees are two-thirds of the loss ($13,406 of $19,687); even at
  zero fees the strategy loses ~$6,281 gross — the churn is not
  purely a fee story, the entries themselves are negative-EV.
- Funding is OFF in this run; the near-50/50 long/short mix
  means funding would not change the sign of the result.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).
