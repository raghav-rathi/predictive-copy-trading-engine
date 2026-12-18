# dow_hammer_lead_lag — Calibration (batch 69)

## Question
Batch 68 found contemporaneous daily correlation rho +0.114
(calendar non-overlap). Does one book's realised PnL lead the
other's at 1-5 day lags — a shared regime factor arriving in
one book first — which would make pooling less diversifying
than the contemporaneous number suggests?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) max |rho| over lags -5..+5 excluding 0
<= 0.30; (2) contemporaneous |rho| <= 0.30. Fails closed if
either book has zero daily variance.

## Method
Daily realised net per underlying (UTC exit date, zero-filled
union calendar); Pearson cross-correlation at each lag (dow
shifted vs hammer); report argmax lag. Taker sensitivity
reported, gate on haircut only.

## Limitations
Zero-filled idle days mechanically depress correlations;
exit-date bucketing smears multi-day holds; 11 lags on ~280
days invites multiple-comparison noise (max |rho| biased up).

Result: PASS — no lead-lag structure: max |lagged rho| 0.113 at lag +5 (gate <=0.30), contemporaneous +0.120. Neither book predicts the other at 1-5 day lags; pooling diversification is not undermined by a lagged shared factor.
