# winner_ulcer_index — Calibration (batch 75)

## Question
Batch 65 put max drawdown at 3.43% and batch 70 found the book
underwater 77.9% of days. Max DD is one point; what is the
depth-times-duration pain of holding this book, and the return
per unit of that pain (Martin ratio)?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. Ulcer index <= 2.0%;
2. Martin ratio (annualised return / Ulcer) >= 2.0.
FAIL means the ride is too painful for the return. Fails closed
if <30 pooled trades. Thresholds fixed before any batch-75 run;
not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 74 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798120800000). Daily equity: $60k start (6
books x $10k), each trade booked on its exit day, forward-filled
between exits. Ulcer = sqrt(mean(drawdown_pct^2)) vs running
peak; pain index = mean drawdown %; Martin = annualised return
/ Ulcer. Per-underlying curves use the same $60k base for
comparability (not their own capital). Diagnostic only, same
trades; counted print is the dow+hammer re-run extended 1 day,
not new alpha, not double-counted.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Exit-day booking ignores intra-trade
mark-to-market, so true pain is understated. Annualisation over
a ~285-day window is arithmetic, not a forecast. The 2.0% / 2.0
bars are judgement calls fixed a priori.

Result: PASS — Ulcer 1.115% vs gate <= 2.0%, Martin 18.86 vs gate >= 2.0 (Martin flattered, discounted in BACKTEST.md).
