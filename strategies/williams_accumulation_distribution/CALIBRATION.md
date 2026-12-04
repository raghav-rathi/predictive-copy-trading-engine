# Williams Accumulation/Distribution — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| WAD definition | TA-Lib `wad`: TRH = max(prev close, high), TRL = min(prev close, low); add (close - TRL) if close > prev close, (close - TRH) if close < prev close, 0 if equal; cumulative | The spec, verbatim from the TA-Lib definition. First bar is 0 (no prior close). |
| Oscillator SMA | 13 bars | The spec: WAD - SMA(WAD, 13). |
| Trend filter | EMA(20) | The spec: close above/below EMA(20) confirms the cross direction. |
| Entry | oscillator cross of 0 + close on the right side of EMA(20) | The spec. |
| Exit | opposite oscillator cross (no EMA condition) | The spec: a position closes as soon as the accumulation regime flips, even if price has not crossed its EMA. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | EMA(20) needs 20 bars; 30 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped SMA(13)** | **2204** | **23.4%** | **-16145.24** | **0.68** | **11622.43** |
| Alt SMA(8) | 2623 | 22.4% | -19439.58 | 0.60 | 12367.38 |
| Alt SMA(26) | 1629 | 21.5% | -13059.33 | 0.69 | 9657.65 |

The faster oscillator is worse (-$19,440, PF 0.60): an
8-bar average tracks WAD more closely, so the oscillator
crosses zero even more often (2,623 trades) and churns
harder. The slower oscillator is less bad (-$13,059, PF
0.69 on 1,629 trades) — fewer crosses, fewer losses — but
it is still a large loser with a 21.5% win rate, so it was
NOT adopted: smoothing a whipsaw does not turn it into an
edge, and picking SMA(26) after seeing the numbers would be
tuning to this window. The sweep's real message is that the
loss shrinks as the signal fires less often, i.e. the
expected value of each additional trade is negative.

## Spec decisions / ambiguities

1. **WAD is price-only.** No volume enters anywhere, by
   design — the TA-Lib definition uses only open/high/low/
   close. This is stated in the README and the strategy
   description, not hidden.
2. **First bar is 0.** With no prior close there is no TRH/
   TRL and no increment; the cumulative sum starts at 0.
3. **Equal closes add 0**, per the definition, even when the
   bar's high/low extend beyond the prior close.
4. **Exits ignore the EMA filter.** Entries require the
   close on the right side of EMA(20); exits fire on the
   oscillator cross alone. An exit can therefore fire while
   price is still on the EMA's "right" side — that is the
   spec, and it is why signal exits dominate the exit mix.
5. **Crosses use the strict helpers** from strategies/base.py
   (crossed_above/below): the oscillator must be strictly
   past 0 with the prior bar at or below 0.

## What the exits actually did

Shipped run (2,204 trades): 1,568 trades ended on the signal
exit (the oscillator crossing back) and only 636 on the
harness stop / trail. This is the opposite of the usual
stop-heavy mix: the signal exit is fast because the
oscillator whipsaws — it crosses, the trade is entered, and
the oscillator crosses straight back for a small loss. The
strategy is exit-dominated by its own signal, which is the
churn mechanism behind the -54.9% combined MaxDD.

No bug fixes requiring re-runs, no PnL-selected tuning.
