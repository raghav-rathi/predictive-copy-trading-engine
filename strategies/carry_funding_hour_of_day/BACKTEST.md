# carry_funding_hour_of_day — backtest (batch 72)

Basket (equal-weight, 6,760 aligned hours, APR 7.34%, net
+$1,699 on $30k): best 4 UTC hours (02, 05, 16, 14) =
17.5% of net funding income (gate <=30%; uniform = 16.7%),
worst 4 (22, 11, 00, 21) = 16.0%. Basket slot APRs span only
6.98% (21Z) to 7.74% (02Z) — no hour is special. Best-4 APR
contribution 1.28pp of the 7.34% total vs worst-4 1.17pp.
Kruskal-Wallis across the 24 hour groups: H = 17.0, df 23,
p = 0.81 — no detectable hour-of-day effect.

Per coin ($10k each): BTC APR 6.16%, net +$475, best4
[05,15,02,16]Z = 17.9%, worst4 = 15.4%, slot APR 5.64-6.79%,
KW H = 15.9, p = 0.86. ETH 6.16%, +$475, best4
[15,10,12,08]Z = 18.3%, worst4 = 14.8%, slot APR 5.13-6.88%,
H = 16.4, p = 0.84. HYPE 9.70%, +$749, best4 [02,23,03,01]Z
= 18.1%, worst4 = 15.7%, slot APR 9.00-10.57%, H = 11.4,
p = 0.98. Best-hour sets disagree across coins — consistent
with noise around a flat profile, not a session effect.

Verdict: **PASS**, comfortably. Carry income accrues almost
uniformly across the UTC day; there is no hour a holder must
be awake or specially margined for, and no hour-selection
overlay to chase (best-4 selection would add entry/exit
costs to harvest a ~0.8pp-of-net in-sample tilt). Caveats:
funding only (spot drag/fees/liquidation not modelled);
hourly funding is serially correlated so KW p-values are
optimistic — but H itself is below its df, so the flat
profile does not hinge on the p-value. One regime.
