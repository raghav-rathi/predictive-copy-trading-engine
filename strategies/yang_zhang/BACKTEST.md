# Yang-Zhang Volatility Expansion — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive; last bar
2026-11-29 13:00 UTC): 6,232 bars BTC/ETH, 6,230 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=80 bars.

## Results (shipped config: YZ vol window 20, vol SMA 60,
EMA(20); entry on yz_vol crossing above its SMA with the
close on the EMA20 side; exit on vol crossing back below
its SMA or the close crossing the wrong side of EMA20;
2xATR stop, 3xATR trail, 72-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 146 | 36.3% | -$544.68 | -5.4% | -0.41 | -19.7% | -$3.73 | 0.89 | $1,420.01 |
| ETH | 139 | 30.9% | -$2,014.66 | -20.1% | -1.99 | -24.0% | -$14.49 | 0.65 | $960.51 |
| HYPE | 138 | 37.7% | +$92.14 | +0.9% | +0.16 | -9.4% | +$0.67 | 1.02 | $676.31 |
| **Combined** | **423** | **35.0%** | **-$2,467.20** | **-8.2%** | **-1.07** | **-12.1%** | **-$5.83** | **0.84** | **$3,056.82** |

Exit-reason breakdown: BTC signal 85 / stop 61; ETH signal 78 /
stop 61; HYPE signal 94 / stop 44. No max-hold exits, no
targets (target is off). Net % is the final-equity return
($30k combined -> $27,532.80); Net $ is the sum of
closed-trade PnL.

## Verdict: a loser, and this time not only a fee loser

Combined -$2,467.20 on 423 trades (win rate 35.0%, PF 0.84)
is a loser. Gross PnL before the $3,056.82 of fees is
+$589.62, so the signal does find slightly positive pre-cost
drift -- BTC +$875.33 and HYPE +$768.45 gross -- but ETH is
negative even before costs (-$1,054.16 gross) and drags the
whole strategy under once fees are added. The signal exit
does most of the work (257 of 423 trades): volatility
expands, the trade is entered, volatility contracts again,
and the trade is closed -- usually for a small win or small
loss. The 2xATR stop takes the other 166, and those are the
expensive ones: the average losing trade is bigger than the
average winner (PF 0.84 at a 35.0% win rate). Side split is
the honest detail: longs are roughly breakeven combined
(+$155.50: BTC -$35, ETH -$1,060, HYPE +$1,251) while
shorts lose on every coin (-$2,622.70: BTC -$510, ETH -$954,
HYPE -$1,159). In a mostly down-drifting window, the short
side of a vol-expansion trigger still loses -- expansions
in a downtrend are mostly counter-trend squeezes that the
EMA20 gate lets through and the stop then pays for. HYPE is
the only profitable coin (+$92.14, PF 1.02, Sharpe +0.16),
and it is a rounding error: $92 on $10k over 8.5 months.
Honest read: the estimator works as advertised (realized
vol does expand before moves), but "vol expanded + trend
filter" on 1h bars has no post-cost edge, ETH is negative
before costs, and the short side is the drag.

## Comparison with garman_klass_volatility and parkinson_volatility (same batch-50 window, same trade structure)

Same pinned batch-50 window, re-run for the siblings with
`scripts/run_pinned_backtest50.py` (BTC/ETH 6,232 bars, HYPE
6,230): Garman-Klass combined -$2,389.30 on 428 trades (fees
$3,058.24); Parkinson combined -$661.94 on 426 trades (fees
$3,021.12). Yang-Zhang (-$2,467.20) lands essentially tied
with Garman-Klass and well behind Parkinson. Per coin:
Yang-Zhang is the best of the three on BTC (-$545 vs -$814
GK vs -$1,217 Parkinson), the worst on ETH (-$2,015 vs
-$1,460 GK vs -$1,089 Parkinson), and in the middle on HYPE
(+$92 vs -$115 GK vs +$1,644 Parkinson, PF 1.32, Sharpe
+1.34). The overnight term -- the one thing Yang-Zhang adds
over its siblings -- re-times a handful of entries and
exits, and the re-timing is a wash: it helps BTC, hurts ETH,
and leaves the combined result within $78 of Garman-Klass.
All three share the same failure mode (shorts lose
everywhere, fees eat the gross edge), so the estimator is
not what decides outcomes here. None of the three is
shippable: the best combined result in the trio is still a
loser after costs.

## Mechanism

indicators.py: per-bar Yang-Zhang variance terms -- overnight
ln(O/C_prev)^2, open-to-close ln(C/O)^2, Rogers-Satchell
ln(H/C)*ln(H/O) + ln(L/C)*ln(L/O) -- each clipped at >= 0
per bar, averaged over 20 bars, combined as
mean(overnight) + k*mean(oc) + (1-k)*mean(RS) with
k = 0.34/(1.34 + (n+1)/(n-1)) = 0.13904433921653034 for
n = 20, clipped at >= 0, square-rooted to yz_vol;
SMA(yz_vol, 60); EMA(close, 20); ATR(14) for risk.
signals.py enters on crossed_above(yz_vol, yz_vol_sma)
gated by close vs EMA20 (long above, short below), enters
neither if both would fire on one bar (impossible in
practice -- the close cannot be both above and below
EMA20), and exits on crossed_below(yz_vol, yz_vol_sma) or
the close crossing the wrong side of EMA20. The house
2xATR stop / 3xATR trail sit behind the signal exit, with
a 72-bar max hold that never binds.

Sources: Yang & Zhang (2000), "Drift-Independent Volatility
Estimation Based on High, Low, Open, and Close Prices" --
https://www.luxalgo.com/library/concept/yang-zhang-estimator/
and https://docs.wickra.org/Indicators/Indicator-YangZhangVolatility

## Limitations

- 423 trades is a decent sample, but the combined result
  (-$2,467) is small relative to per-trade noise
  (expectancy -$5.83 +/- a large standard error): the
  "loser" verdict is firm on costs, soft on the signal.
- The 72-bar max hold never binds (0 trades) -- the signal
  exit and the stop do all the exiting.
- Single ~8.5-month crypto window, all three coins in the
  same down-drifting regime for much of it; funding
  unmodeled; next-bar-open execution vs idealized entry.
- Never tune the shipped vol window or vol-SMA length on
  this window.
