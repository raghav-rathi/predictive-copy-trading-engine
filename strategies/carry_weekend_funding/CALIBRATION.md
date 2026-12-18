# carry_weekend_funding — Calibration (batch 69)

## Question
Funding is set by perp positioning, which thins when TradFi is
closed. Does weekend (Sat/Sun UTC) funding pay materially less
than weekday funding? A dead weekend means 7-day carry holds
earn a 5-day rate.

## Gate (pre-registered, before running)
PASS iff BOTH: (1) basket weekend funding APR > 0%; (2) basket
weekend/weekday APR ratio >= 0.5. Per-coin APRs and positive
shares reported either way.

## Method
Hourly funding per coin over the batch-69 window, split by UTC
day-of-week of the hour-open; APR = mean hourly rate x 8760;
basket pools all coin-hours.

## Limitations
UTC weekend is a proxy (Asia trades into Saturday UTC);
mean APR is dominated by rich-funding episodes, so medians
would differ; one regime, in-sample.

Result: PASS — weekends pay nearly weekday rates: basket weekend APR 6.94% vs weekday 7.47% (ratio 0.93, gate >=0.5). No dead-weekend discount; 7-day carry holds earn a 7-day rate.
