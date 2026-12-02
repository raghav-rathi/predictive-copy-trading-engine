# Vortex Indicator (Confirmed Cross) — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Vortex window | 14 | The canonical Botes & Siepman period. |
| Entry | VI cross + crossing line rising vs prior bar | The spec: the cross must be driven by the new leader strengthening, not the old leader collapsing. |
| Exit | plain opposite VI cross | The spec: exits are not confirmation-gated, so a position is not held through a full reversal while waiting for a confirmed flip. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | VI needs 14 bars; 30 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (14, confirmed)** | **1855** | **30.9%** | **-6447.69** | **0.89** | **13429.07** |
| Alt plain cross (14, no confirmation) | 1988 | 30.9% | -7321.37 | 0.88 | 14088.40 |
| Alt (21, confirmed) | 1524 | 31.8% | -6281.59 | 0.86 | 10981.78 |

The confirmation is worth ~$874 and 133 fewer trades vs the
plain cross — the filter does what it claims (removes weak
crosses), but the remaining crosses still lose. A longer 21-bar
window loses slightly less in dollars (-$6,282) with fewer trades,
but on a worse profit factor (0.86) and worse Sharpe (-1.53), so
it is not an improvement in edge — just fewer, slightly luckier
trades. Neither alternate was adopted: picking either on this
window would be PnL-tuning a still-losing configuration.

## Spec decisions / ambiguities

1. **First bar VM values.** VM+/VM- on bar 0 have no prior
   low/high, so they are 0; VI is NaN for the first 13 bars and
   first valid on bar 14 (index 13), when the 14-bar sums are
   complete.
2. **Zero TR sum.** If the rolling 14-sum of true range is 0
   (flat prices), VI is NaN and no signal fires.
3. **Rising means strictly greater.** The crossing line must be
   strictly above its prior-bar value; flat does not confirm.
4. **Exit is not confirmation-gated.** A long exits on any VI-
   cross above VI+, even if VI- is falling that bar.
5. **Difference vs strategies/vortex.** That strategy trades the
   plain 14-period cross with no filter (columns `vi_pos` /
   `vi_neg`, every cross an entry). This strategy requires the
   crossing line to be rising (columns `vi_plus` / `vi_minus`),
   which is the only intentional difference.

## What the exits actually did

Shipped run (1,855 trades): 818 trades ended on the harness stop
/ trail and 1,037 on the signal exit (the plain opposite cross).
The exit mix is roughly balanced, unlike band-tag strategies
where the stop dominates — the Vortex cross flips fast enough
that the signal exit usually fires first; the problem is the
entries, not the exits.

No bug fixes requiring re-runs, no PnL-selected tuning.
