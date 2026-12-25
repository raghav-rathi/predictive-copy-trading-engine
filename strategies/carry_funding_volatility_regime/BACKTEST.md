# carry_funding_volatility_regime — backtest (batch 76)

Window t in [1773525600000, 1798207200000); 6,856 aligned
funding hours, 272 causal daily samples (trailing-7d basket
funding std vs forward-7d basket APR). Basket APR 7.36%,
funding income $1,728 on $10k/coin always-on (funding income
only, spot costs/drag not modelled — an upper bound, and the
same always-on book other carry units report; not additive
with them, i.e. not double-counted).

Forward-7d APR by trailing-std quintile (mean trailing std
in bp/h): Q1 0.027bp → 8.43%, Q2 0.041bp → 8.10%,
Q3 0.050bp → 7.55%, Q4 0.061bp → 6.30%, Q5 0.087bp → 6.78%
(median 8.12%). Q5−Q1 spread −1.65pp. Pearson corr −0.197,
Spearman −0.199. Trailing APR per quintile: Q1 9.37% (the
calm weeks are the high, steady funding weeks), Q5 7.93% —
so the confound flagged in CALIBRATION runs against the
hypothesis, not for it: volatile weeks neither start higher
nor forward higher.

Verdict: **FAIL** the pre-registered gate (spread >= +2.0pp)
by a wide margin, wrong sign. Honest read: funding
volatility marks funding about to decay (spikes revert,
batch 74 half-life 5.9h), while calm funding is the pinned,
persistent kind that actually pays. Sizing carry up in
high-vol regimes would buy the worst forward weeks. The one
caveat is Q5's median (8.12%) vs mean (6.78%): most volatile
weeks forward fine, a minority collapse — vol is a left-tail
marker, not a level marker. Carry stays always-on basket;
no regime sizing.
