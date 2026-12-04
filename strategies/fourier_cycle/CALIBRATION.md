# Rolling FFT Dominant Cycle — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| FFT window | 128 bars | Power of two (clean FFT bins), ~5.3 days of hourly bars — long enough to resolve 8–64-bar cycles, short enough to adapt. |
| Dominant-period band | 8–64 bars (bins k=2..16) | The spec: cycles shorter than 8 bars are noise at 1h, longer than 64 bars do not fit twice in the window. |
| Detrend | least-squares linear on log closes | Removes drift so the spectrum measures cycle, not trend (Ehlers-style preprocessing). |
| Concentration entry / exit | > 0.25 / < 0.15 | The spec: trade only when one cycle owns a quarter of the spectrum; exit when it dissolves below 15%. |
| Trend filter | EMA(50) | The spec: price must be on the cycle's side of the medium trend. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 180 | 128-bar window + EMA(50) + margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (conc 0.25 / 0.15)** | **264** | **39.8%** | **+3,384.27** | **1.27** | **2,202.30** |
| Alt A looser (conc 0.15 / 0.10) | 489 | 37.0% | +571.39 | 1.03 | 4,056.54 |
| Alt B stricter (conc 0.35 / 0.20) | 132 | 43.9% | +2,133.92 | 1.35 | 973.98 |

The looser filter trades almost twice as often for a fifth of the
net — the extra entries are noise cycles, and fees eat them
($4,057). The stricter filter has the best PF (1.35) on a third
of the fees but lower net (+$2,134): it skips real cycles along
with the noise. Shipped stays best on net $ and was fixed a
priori, so neither alternate was adopted.

## Spec decisions / ambiguities

1. **"Rising quadrant" is literal.** Long needs phase in
   (−π/2, +π/2) with dphase > 0; short needs |phase| > π/2 with
   dphase < 0. A steadily advancing cycle almost always has
   dphase > 0, so the short leg barely fires in practice: 14
   short entries vs 299 long entries across the three coins
   (all 14 shorts net-negative, −$234.51 combined). The
   strategy is effectively long-only on real data; that is a
   property of the spec as written, not a bug.
2. **Concentration denominator is total power over bins k=1..64**
   (DC excluded), per the spec's "peak power / total power".
3. **dphase is the unwrapped phase advance.** The phase series
   is unwrapped over valid bars only (unwrapping across the
   leading NaNs would poison the series), then differenced.
   A pure 32-bar cosine advances 2π/32 per bar (unit-tested).
4. **Flat windows have no power.** Total power below 1e-18
   (floating residue of a constant series) returns NaN period,
   0 concentration, 0 phase — no entry can fire.
5. **Entry is edge-based on the full condition**, not on a
   phase cross: the first bar where phase quadrant + dphase
   sign + concentration + EMA filter all hold.

## What the exits actually did

Shipped run (264 trades): 199 trades ended on the harness stop
and only 65 on the signal exit (phase turn / concentration
collapse). Like ma_ribbon, the stop-heavy mix says the cycle
exit is slow — by the time the phase turns, price has usually
already hit the 2xATR stop. Entries are roughly breakeven on
BTC and strong on HYPE; the exit timing decides the result.

## Ehlers' caveat, stated honestly

Ehlers himself warns that FFT resolution is poor on noisy
market data: a 128-bar window gives 1-bar frequency resolution
only at the bin spacing, spectral leakage smears power across
neighbouring bins, and the "dominant period" on real closes
clusters at the long end of the band (mean dom_period 53–55
bars here — the spectrum is dominated by slow drift, not a
clean cycle). The concentration filter is what keeps this from
being pure noise-chasing, and the backtest's HYPE dependence
means the +$3,384 should be read as "one window, one coin
carrying it", not as a validated cycle edge.

No bug fixes requiring re-runs, no PnL-selected tuning.
