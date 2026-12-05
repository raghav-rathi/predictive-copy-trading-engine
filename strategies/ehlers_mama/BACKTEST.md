# MESA Adaptive Moving Average — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 234 | 30.8% | -1119.43 | -0.58 | -25.4% | -4.78 | 0.89 |
| ETH | 226 | 32.3% | 612.42 | 0.47 | -10.9% | 2.71 | 1.06 |
| HYPE | 216 | 37.0% | 2057.88 | 1.25 | -20.3% | 9.53 | 1.20 |
| **Combined** | **676** | **33.3%** | **1550.88** | **0.50** | **-11.0%** | **2.29** | **1.05** |

Total fees: $5,659.99.
Combined start equity: $30,000.00, end equity: $31,550.88.

Exit mix: BTC stop 187 / signal 47; ETH stop 191 / signal 35;
HYPE stop 193 / signal 23 — 571 stop exits vs 105 signal exits
overall. The signal exit is slow: by the time MAMA crosses back,
price has usually already hit the 2xATR stop.

## Long / short split

| Side | Entries signalled | Trades | Net $ |
|---|---|---|---|
| Long | 341 (BTC 118, ETH 114, HYPE 109) | 338 | +825.57 |
| Short | 341 (BTC 118, ETH 114, HYPE 109) | 338 | +725.31 |

Both legs are net-positive and near-identical in count — the
flip system is symmetric and the MAMA cross is directionally
balanced here. The HYPE long leg (+$2,080.28) is the best leg;
the BTC long leg (-$814.88) is the worst. (Long + short nets
sum to +$1,550.88 exactly.)

## Adaptive diagnostics (over the window, post-warmup)

| Coin | Mean alpha | Mean estimated period |
|---|---|---|
| BTC | 0.154 | 22.1 bars |
| ETH | 0.152 | 22.0 bars |
| HYPE | 0.150 | 23.3 bars |

The estimated dominant period sits at ~22 bars on all three
coins (alpha ~0.15) — the Hilbert chain is measuring a
consistent ~1-day cycle in hourly crypto, not coin-specific
structure. The period estimate is stable across coins, which
is either a real common cycle or the estimator's preferred
operating point on noisy data; the backtest cannot distinguish
the two.

## Verdict

NET POSITIVE but thin: +$1,550.88 combined (Sharpe 0.50,
MaxDD -11.0%, PF 1.05) on 676 trades. It is the best of the
three Ehlers strategies this batch on Sharpe and MaxDD, and the
only one with a net-positive short leg — but the sweep
(CALIBRATION.md) shows both limit alternates flip the result
negative, so the edge, if any, lives on a knife-edge. Remove
HYPE and the combined result is -$507.01 on 460 trades. One
window, three coins, no walk-forward — do not read this as a
validated edge.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- HYPE-dependent: remove HYPE and the combined result is
  -$507.01 — the "positive" headline needs HYPE's long leg.
- Limit-sensitive: both sweep alternates lose ~$650–$980, so
  the shipped +$1,551 is not a robust plateau.
- Stop-heavy exit mix (571/676 on the stop) — the signal exit
  rarely gets to act first.
- Funding is OFF in this run; the always-in system holds a
  position ~100% of the time, so funding would be a material
  real-world cost on the long leg.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).
