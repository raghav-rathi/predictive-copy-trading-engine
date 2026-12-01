# Volatility Contraction Pattern (Minervini VCP) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=120 bars.

## Results (shipped config: long on VCP breakout close above
the base high on >1.3x volume, exit on a close below the
base low; 2xATR stop, 3xATR trail, 4xATR target = 2x risk,
240-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 14 | 28.6% | -$439.51 | -4.40% | -0.95 | -6.3% | -$31.39 | 0.56 | $178.73 |
| ETH | 7 | 28.6% | -$131.78 | -1.32% | -0.51 | -3.9% | -$18.83 | 0.75 | $74.01 |
| HYPE | 7 | 28.6% | -$296.45 | -2.96% | -0.92 | -3.9% | -$42.35 | 0.02 | $38.63 |
| **Combined** | **28** | **28.6%** | **-$867.74** | **-2.89%** | **-1.32** | **-3.9%** | **-$30.99** | **0.52** | **$291.37** |

Exit-reason breakdown: BTC stop 10 / target 3 / signal 1;
ETH stop 5 / target 2; HYPE stop 7. Combined: stop 22,
target 5, signal 1, no max-hold exits. Net % is the
final-equity return ($30k combined -> $29,132.26); no
position was open at the last bar, so Net $ equals the
equity move exactly.

Signal-to-trade note: 30 breakout signals fired
(BTC 15, ETH 8, HYPE 7) but only 28 trades were taken;
the two unfilled signals (BTC bar 2657, ETH bar 667)
fired while a position was already open, and the
one-position-at-a-time rule skipped them. No signal
fired on the final bars.

## Verdict: a clean loser, on every coin

Combined -$867.74 on 28 trades (win rate 28.6%, PF 0.52,
Sharpe -1.32) loses on all three coins with the same
28.6% win rate, which is the shape of a setup that does
not work on this data rather than a coin-specific fluke.
HYPE is the worst split (PF 0.02 -- 7 trades, 7 stops,
essentially no winning trade at all). The 2x-risk
target fired 5 times, so the winners that did land were
allowed to run; there just were not enough of them --
22 of 28 exits are hard stops, and the base-low signal
exit fired exactly once. A base that breaks out and
then immediately retests its low is, on 1h crypto,
usually just a failed breakout, and the pattern as
specified buys every one of them.

Honest read: the VCP is rare (30 signals in ~8.5 months
across three coins) and, on this window, reliably wrong.
The daily-stock pattern does not survive the transfer
to 1h crypto: bases that take weeks to form on daily
charts compress into days here, and the "tightening"
that signals seller exhaustion on daily bars is mostly
noise on hourly bars. See CALIBRATION.md -- every
variant tested loses too, so this is not a parameter
problem.

## Mechanism

indicators.py computes EMA(50), Wilder ATR(14) and
vol_ma20. signals.py runs a causal state machine over
3-bar-confirmed swing highs/lows: anchor on a swing
high above a rising EMA50, measure pullback 1
(depth + ATR at the low), require pullback 2 to be
< 0.8x as deep with a lower ATR, optionally a third
contraction on the same test, then arm the base
(`vcp_pending_high` / `vcp_pending_low`). long_entry
fires on a close above the base high with volume >
1.3x its average while the EMA50 is still rising, and
consumes the base. The base low is frozen at the
breakout bar (`vcp_stop_level`); long_exit fires on a
close below it. The house 2xATR stop / 3xATR trail /
4xATR target sit behind the signal exit, with a
240-bar max hold.

Source: Mark Minervini, Trade Like a Stock Market
Wizard (2013) --
https://patternswizard.com/volatility-contraction-pattern/

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 28 trades is a thin sample; the per-coin splits (14/7/7)
  are thinner, and the three coins are not independent bets.
- The VCP is a daily-chart stock pattern; the 1h crypto
  port is an adaptation, and the swing-confirmation lag,
  EMA-hold tolerance, minimum pullback depth and base
  staleness cap are implementation choices (see README.md)
  rather than Minervini's own rules.
- Never tune the shipped config on this window.
