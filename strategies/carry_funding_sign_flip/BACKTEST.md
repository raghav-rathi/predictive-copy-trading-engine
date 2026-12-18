# carry_funding_sign_flip — backtest (batch 69)

Per coin (hourly, batch-69 window): BTC posShare 81.9%,
flips/day 2.26, median positive run 4h, max 468h, median
negative run 2h, max 45h. ETH 82.5%, 2.25/day, med 4h,
max 536h. HYPE 90.1%, 2.54/day, med 5h, max 325h, max
negative run only 13h. Basket positive share 84.8%, pooled
median positive run 4h.

Verdict: **FAIL** the run-length leg (share leg passes
easily). Funding sign is a high-frequency coin flip around a
positive mean: typical positive runs last hours, and the
84.8% share comes from a right tail of multi-week runs.
Implication: sign-based entry/exit timing for carry is noise
at hourly scale — consistent with always-on beating selective
carry (batch 61) and the persistence trigger rarely firing
(batch 65). Hold through flips; do not trade the sign.
