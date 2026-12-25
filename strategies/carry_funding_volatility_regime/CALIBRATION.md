# carry_funding_volatility_regime — Calibration (batch 76)

## Question
Does a volatile funding week pay? If trailing funding-rate
volatility marks a crowded, high-carry regime, the following
week's basket funding APR should be materially higher than
after a calm week — enough to justify sizing carry up (or
demanding a volatility premium) in high-vol regimes. If not,
funding volatility is just noise around the same carry and
regime-based sizing has nothing to stand on.

## Gate (pre-registered, before running)
PASS iff Q5 − Q1 forward-7d basket funding APR spread
>= 2.0 percentage points, where Q1/Q5 are the lowest/highest
quintiles of trailing-7d funding-rate volatility (below).
FAIL means high funding volatility is not compensated by
higher forward carry at a tradeable size. Threshold fixed
before any batch-76 run; not tuned after.

## Method
Hourly funding, window t in [1773525600000, 1798207200000),
BTC/ETH/HYPE aligned on common timestamps; basket rate =
mean across coins each hour. Causal daily sampling: every
24h, trailing-7d (168h) sample standard deviation (ddof=1)
of the basket hourly rate over [i−168, i) vs forward-7d
basket funding APR over [i, i+168) (mean hourly rate × 8760).
Samples require contiguous hourly timestamps across both
windows. Quintiles split the sampled trailing-std values
into five equal-count groups (descriptive sorting; the
feature itself is strictly trailing, no forward data enters
it). Always-on carry accounting as batch 62 ($10k/coin,
short perp + long spot); funding-income diagnostic only,
spot leg/drag not modelled, no regime trades simulated.

## Limitations
Quintile cutoffs are full-sample (descriptive), so this is
not a live threshold rule — a tradable version needs
expanding-window cutoffs. Daily samples with 7d windows
overlap heavily; quintile means are descriptive, not a
significance test. Trailing std and trailing level are
correlated (a high-funding week is usually a volatile one),
so a Q5 premium may be level persistence, not volatility
compensation — trailing APR per quintile is reported
alongside to expose that confound.

Result: FAIL — Q5-Q1 forward-7d APR spread -1.65pp vs gate >= +2.0pp (272 samples). See BACKTEST.md.
