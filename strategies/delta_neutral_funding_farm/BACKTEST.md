# Delta-Neutral Funding Farm — Backtest

Window: t in [1773525600000, 1796392800000) =
2026-03-14 22:00 UTC → 2026-12-04 14:00 UTC (6,352 hourly bars).
Custom funding-accrual runner (NOT the directional harness):
$10,000 fixed notional, hourly funding accrual at +rate for the
short perp, 4-leg switch cost $22.00, 2-leg open/close cost
$11.00. Sign convention: funding_rate > 0 means longs pay
shorts, so the short perp EARNS +rate (verified against
strategies/funding_fade and strategies/backtest.py
funding_pnl_usd).

## Results

| Metric | Value |
|---|---|
| Funding earned (gross) | $660.04 |
| Fees (open/close + switches) | $264.00 |
| Net $ | $396.04 |
| APY on $10,000 | 5.46% |
| Switches | 11 |
| Opens / closes | 1 / 1 |
| Hours invested | 6,206 / 6,352 (97.7%) |

Fee check: 11 switches × $22.00 = $242.00 + open $11.00 +
window-end close $11.00 = $264.00. ✓

## Per-coin breakdown

| Coin | Hours held | Funding $ | Switches to | Opens |
|---|---|---|---|---|
| BTC | 281 | 28.78 | 2 | 0 |
| ETH | 1,005 | 78.43 | 4 | 0 |
| HYPE | 4,920 | 552.83 | 5 | 1 |

HYPE did the work: 77.5% of window hours held, 83.8% of the
funding earned. The farm opened on HYPE (Mar 20, 23:00 UTC —
the first bar with a valid 7d average; see below) and rotated
through ETH and BTC only when their 7d averages beat HYPE's by
more than 2.68 APY points.

## 7d-average funding series stats (over window bars, %/hr)

| Coin | Mean 7d avg | Min 7d avg | Max 7d avg | Hours ranked top | Hours 7d avg < 0 | Mean hourly rate |
|---|---|---|---|---|---|---|
| BTC | 0.0007% | -0.0008% | 0.0015% | 868 (13.7%) | 572 | 0.0007% |
| ETH | 0.0007% | -0.0014% | 0.0014% | 1,541 (24.3%) | 570 | 0.0007% |
| HYPE | 0.0011% | 0.0001% | 0.0028% | 3,943 (62.1%) | 0 | 0.0011% |

HYPE's 7d average funding never went negative all window
(min +0.0001%/hr) while BTC/ETH each spent ~570 hours negative
— that is why the farm kept coming back to HYPE. Note the
rates are far below the research note's figures (BTC +0.00119%/
hr ≈ 10.4% APR, ETH 10.6%, from a 60-day sample): this 8.7-month
window spans the Dec 2026 crash regime, where funding
compressed across all three coins. Mean hourly rates here annualise
to ~6.1% (BTC/ETH) and ~9.6% (HYPE).

## Switch/close events

- 2026-03-20 23:00 UTC open: None → HYPE
- 2026-04-10 18:00 UTC switch: HYPE → ETH
- 2026-04-16 01:00 UTC switch: ETH → HYPE
- 2026-05-21 09:00 UTC switch: HYPE → ETH
- 2026-06-01 20:00 UTC switch: ETH → HYPE
- 2026-09-01 09:00 UTC switch: HYPE → BTC
- 2026-09-08 12:00 UTC switch: BTC → ETH
- 2026-09-21 04:00 UTC switch: ETH → HYPE
- 2026-09-30 14:00 UTC switch: HYPE → ETH
- 2026-10-13 01:00 UTC switch: ETH → HYPE
- 2026-10-25 13:00 UTC switch: HYPE → BTC
- 2026-10-30 03:00 UTC switch: BTC → HYPE
- 2026-12-04 13:00 UTC close@window-end: HYPE → None

No mid-window close to flat ever fired: the held coin's 7d
average never turned negative while held (the farm was on BTC
Sep 1–8 and Oct 25–30, both inside BTC's positive stretches).

## Verdict

NET POSITIVE yield, modest and HYPE-regime-dependent: +$396.04
(5.46% APY) on $10,000, 97.7% invested. The farm earned what
the funding regime offered — HYPE's persistently positive,
elevated funding — and the switch rule kept churn low (11
switches; fees were 40% of gross funding). It is uncorrelated
yield, not alpha: it diversifies the directional book, it does
not 10x. The 360h-horizon alternate (CALIBRATION.md) earned
more in this window by never switching at all, which says the
switches did not pay for themselves here — but that is one
window in which HYPE never faltered, and the shipped rule was
fixed a priori.

## Limitations

- **Spot-leg borrow/custody costs NOT modelled.** The long spot
  leg needs capital held in spot (or borrowed); any borrow,
  custody, or transfer cost comes straight off the $396. The
  net is an upper bound on real yield.
- **No basis risk modelled.** Spot and perp prices are assumed
  to track exactly; a spot–perp basis move would add PnL
  variance the simulation ignores.
- **Single window, single regime.** HYPE's funding never went
  negative in 6,352 hours; a sustained-bear window with
  negative funding would bleed the farm (the close rule only
  fires after the 7d average turns negative, i.e. after days of
  bleeding).
- **First 146 hours flat for a data reason.** The funding cache
  starts only 22h before the window, so the 168h average is
  NaN until bar 146; the farm opens Mar 20, not Mar 14.
- **Funding rates are lower than the research note's sample.**
  Annualised mean hourly rates here are ~6–10% vs the ~10.4–
  10.6% in the note's 60-day sample — the yield depends on the
  funding regime, which compressed into the Dec 2026 crash.
- Execution is assumed perfect: no failed legs, no partial
  fills, no two-leg execution risk (the short and the spot leg
  are assumed to open/close together).
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).
