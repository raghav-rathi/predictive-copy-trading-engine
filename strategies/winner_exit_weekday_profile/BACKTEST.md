# winner_exit_weekday_profile — backtest (batch 81)

Window t in [1773525600000, 1798639200000) (2026-03-14T22:00Z to 2026-12-30T14:00Z exclusive); BTC/ETH 6,976 bars, HYPE 6,974. Pooled dow+hammer rerun, maker-haircut 9bp RT primary, taker 11bp sensitivity. Counted print +$8,863.40/368/PF1.46 — identical to batches 79/80, extra day closed nothing, not new alpha; diagnostic not double-counted.
Exit weekday: Fri n=64 +$7,924.54 (89.4% of net, exp $123.82), Tue n=36 +$4,232.49 (47.8%), Wed +$751.43, Sat +$456.55 (n=7 ungated); Mon n=124 -$1,882.61, Thu n=92 -$2,125.00, Sun -$493.98. Only 3 gated weekdays positive.
Verdict: **FAIL** both legs. This is mechanical, not discovery: dow entries Thu/Fri exit Fri/Tue at 00Z (batch 78), so exit-weekday concentration restates the Thursday-entry dependence (batch 76) in exit clothing. The book remains one calendar bet.
