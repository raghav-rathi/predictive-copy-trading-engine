# carry_funding_sign_flip — Calibration (batch 69)

## Question
Carry v2 requires >=7-day holds. How persistent is the sign of
hourly funding — if positive runs are short and flips frequent,
a held carry book spends much of its life paying funding, and
the always-on APR overstates what a real hold harvests.

## Gate (pre-registered, before running)
PASS iff BOTH: (1) basket share of positive-funding hours
>= 60%; (2) pooled median positive run >= 12h. Per-coin
flips/day, run-length medians/maxes reported either way.

## Method
Hourly funding per coin over the batch-69 window; sign runs
(zero counts as its own sign); positive/negative shares;
flips per day; median/mean/max run lengths; basket = pooled
hours and pooled positive runs across BTC/ETH/HYPE.

## Limitations
Sign persistence is not magnitude persistence (batch 67
autocorrelation covers magnitude); a long thin positive run can
pay less than a short rich one. Window is one regime.

Result: FAIL — funding sign flips ~2.3x/day and the pooled median positive run is only 4h (gate >=12h), despite 84.8% of hours paying. The positive share is carried by rare long runs (max 468-536h), not typical persistence.
