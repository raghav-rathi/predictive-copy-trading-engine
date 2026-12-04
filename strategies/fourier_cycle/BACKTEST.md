# Rolling FFT Dominant Cycle — Backtest

Window: t in [1773525600000, 1796392800000) =
2026-03-14 22:00 UTC → 2026-12-04 14:00 UTC.
Bar counts used: BTC 6352, ETH 6352, HYPE 6350.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 88 | 36.4% | -584.92 | -0.56 | -13.4% | -6.65 | 0.86 |
| ETH | 74 | 39.2% | 1102.33 | 1.21 | -7.9% | 14.90 | 1.34 |
| HYPE | 102 | 43.1% | 2866.86 | 2.42 | -8.9% | 28.11 | 1.56 |
| **Combined** | **264** | **39.8%** | **3384.27** | **1.55** | **-6.6%** | **12.82** | **1.27** |

Total fees: $2,202.30.
Combined start equity: $30,000.00, end equity: $33,384.27.

Exit mix: BTC stop 66 / signal 22; ETH stop 56 / signal 18;
HYPE stop 77 / signal 25 — 199 stop exits vs 65 signal exits
overall. The cycle exit is slow: by the time the phase turns,
price has usually already hit the 2xATR stop.

## Long / short split

| Side | Entries signalled | Trades | Net $ |
|---|---|---|---|
| Long | 299 (BTC 93, ETH 90, HYPE 116) | 250 | +3,618.79 |
| Short | 14 (BTC 6, ETH 3, HYPE 5) | 14 | -234.51 |

The short leg barely fires: a steadily advancing cycle almost
always has dphase > 0, so the mirror condition (phase in the
descending quadrant AND dphase < 0) is nearly unreachable on
real data. Every short lost money. The strategy is effectively
long-only in practice — a property of the spec as written, not a
bug. (Long + short nets sum to +$3,384.28 vs the +$3,384.27
combined figure: 1¢ of rounding.)

## Cycle diagnostics (over the window, post-warmup)

| Coin | Mean dominant period | Mean concentration | Share of bars conc > 0.25 |
|---|---|---|---|
| BTC | 53.5 bars | 0.249 | 45.9% |
| ETH | 53.0 bars | 0.244 | 42.4% |
| HYPE | 54.6 bars | 0.276 | 51.9% |

The dominant period clusters at the long end of the 8–64 band
(the spectrum of detrended log closes is dominated by slow
drift), and the mean concentration sits almost exactly on the
0.25 entry threshold — roughly half the bars pass the filter.
This is the FFT-on-noise reality Ehlers warned about: there is
no clean standing cycle here, and the concentration filter is
doing the work of deciding when the spectrum is peaked enough
to trust.

## Verdict

NET POSITIVE — but read it as one window, one coin carrying it.
+$3,384.27 combined (Sharpe 1.55, MaxDD −6.6%, PF 1.27) is the
second net-positive directional result after batch 43, and the
shape is HYPE-dependent: HYPE contributes +$2,867 of the
+$3,384 while BTC loses. The looser-concentration alternate
(CALIBRATION.md) collapses to +$571 on 489 trades, so the
result is sensitive to the concentration threshold — a
threshold sitting at the median of the concentration
distribution is a fragile place for an edge to live. The
concentration filter demonstrably helps (stricter = higher PF,
looser = fee-churned noise), but nothing here proves a
repeatable cycle edge; a walk-forward check on a fresh window
is the next evidence that would matter.

## Limitations

- Single window (Mar 14 – Dec 4, 2026), three coins, no
  walk-forward validation.
- HYPE-dependent: remove HYPE and the combined result is
  +$517.41 on 162 trades — still positive, but thin.
- Short leg as specified almost never triggers (14 trades);
  the strategy has no tested downside-cycle behaviour.
- FFT resolution on noisy closes is poor by construction
  (Ehlers' own caveat): dominant period piles up at 53–55 bars
  regardless of coin, suggesting the "cycle" is mostly slow
  drift leaking into the lowest bins.
- Funding is OFF in this run (harness default for directional
  strategies this batch); longs pay funding in reality, which
  would shave the long-heavy result.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).
