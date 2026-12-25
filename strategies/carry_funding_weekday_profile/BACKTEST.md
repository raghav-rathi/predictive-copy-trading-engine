# carry_funding_weekday_profile — backtest (batch 76)

Window t in [1773525600000, 1798207200000); 6,856 aligned
funding hours (962–984 per UTC weekday). Basket APR 7.36%,
basket funding income $1,728.05 over the window on $30k
notional (funding income only — spot leg and spot costs/drag
not modelled; same carry book as prior carry units, not new
or double-counted PnL).

Basket APR by UTC weekday: Mon 7.64%, Tue 7.35%, Wed 7.06%,
Thu 7.34%, Fri 8.12%, Sat 7.36%, Sun 6.65% — spread 1.47pp
(Fri best, Sun worst). Per-coin spreads: BTC 1.81pp
(Fri 7.25% / Sun 5.43%), ETH 1.30pp (Wed 7.00% / Fri 5.70%),
HYPE 3.59pp (Fri 11.42% / Wed 7.84%). Kruskal-Wallis on
hourly basket rate: H=19.98, df=6, p=0.0028 (scipy chi-square;
manual tie-corrected H).

Verdict: **PASS** the pre-registered gate (spread 1.47pp
<= 3.0pp). Honest read: the KW p-value says the weekday
distributions are not identical, but with ~5.9h funding
autocorrelation the effective sample is far below 6,856, and
the economic size is what matters: skipping Sundays would
forgo 6.65% APR income to save nothing, and concentrating on
Fridays cannot be harvested without churn costs the diagnostic
does not model. Consistent with batch 69 (weekends pay ~93%):
here Sat 7.36% / Sun 6.65% vs weekday mean ~7.50%. No weekday
timing; carry stays always-on.
