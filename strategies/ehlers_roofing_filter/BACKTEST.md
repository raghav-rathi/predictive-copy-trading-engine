# Roofing Filter — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 492 | 31.9% | -4109.46 | -2.37 | -47.8% | -8.35 | 0.75 |
| ETH | 496 | 33.3% | -3087.75 | -1.53 | -46.3% | -6.23 | 0.83 |
| HYPE | 482 | 35.9% | 2069.18 | 1.02 | -20.0% | 4.29 | 1.10 |
| **Combined** | **1470** | **33.7%** | **-5128.03** | **-1.04** | **-27.0%** | **-3.49** | **0.91** |

Total fees: $9,696.60.
Combined start equity: $30,000.00, end equity: $24,875.42
(the $3.45 gap vs net -$5,128.03 is an open position's
unrealised MTM at the window end).

Exit mix: BTC stop 283 / signal 209; ETH stop 308 / signal 188;
HYPE stop 290 / signal 192 — 881 stop exits vs 589 signal exits
overall. The signal exit fires often (the zero-cross is a
frequent event), but it does not save the strategy: the
signal-exited trades lose on BTC/ETH too.

## Long / short split

| Side | Entries signalled | Trades | Net $ |
|---|---|---|---|
| Long | 755 (BTC 253, ETH 254, HYPE 248) | 735 | -2,636.89 |
| Short | 755 (BTC 253, ETH 254, HYPE 248) | 735 | -2,491.14 |

Perfectly symmetric: 755 entries per side, 735 trades per side,
both legs losing by similar amounts. The only positive leg is
the HYPE long (+$2,225.19); the BTC long (-$2,935.76) is the
worst. (Long + short nets sum to -$5,128.03 exactly.)

## Filter diagnostics (over the window, post-warmup)

| Coin | Share of bars Roof > 0 |
|---|---|
| BTC | 51.7% |
| ETH | 51.6% |
| HYPE | 50.1% |

Roof sits above zero almost exactly half the time on all three
coins — the zero-cross is a coin flip at 1h, and the strategy
flips ~5.5 times a day per coin on that coin flip. At that
frequency the $9,696.60 fee bill is the story: gross PnL before
fees is +$4,568.57, and fees take it to -$5,128.03. The filter
does isolate a cyclic component (unit-tested on clean sines),
but the cyclic component at 1h has no tradeable edge here.

## Verdict

NET NEGATIVE — an honest loser. -$5,128.03 combined (Sharpe
-1.04, MaxDD -27.0%, PF 0.91) on 1,470 trades, with BTC at
-47.8% MaxDD — the worst drawdown of the three Ehlers
strategies this batch. The HYPE leg (+$2,069.18) is the only
positive coin and cannot carry two losing majors. Both sweep
alternates also lose (CALIBRATION.md), so this is not a
parameter problem: the zero-cross of a bandpassed price at 1h
is a whipsaw machine. Do not ship live; the lesson is that a
clean filter response on synthetic sines says nothing about a
tradeable edge on noisy closes.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- HYPE is the only positive coin; BTC/ETH lose on both legs.
- Churn: ~1,470 trades in 266 days; fees ($9,696.60) exceed
  the gross profit (+$4,568.57) by 2x.
- The -47.8% BTC MaxDD is the deepest of this batch's
  strategies — the always-in flip system rides the full
  drawdown of every false cycle.
- Funding is OFF in this run; the always-in system holds a
  position ~100% of the time, so funding would be a material
  real-world cost on the long leg.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).
