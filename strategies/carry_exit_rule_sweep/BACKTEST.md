# carry_exit_rule_sweep — backtest (batch 80)

Window t in [1773525600000, 1798552800000)
(2026-03-14T22:00Z to 2026-12-29T14:00Z exclusive); 6,952
aligned funding hours, $30k equal-weight basket (BTC/ETH/HYPE).
Cost model: maker-haircut 9bp round trip primary (4.5bp per
exit/re-entry transition, entry+final-exit included), taker
11bp and 9bp-per-transition sensitivities; spot drag 2%/yr
only while in market. APR annualises on the full $30k over the
full window whether in or out. Daily checkpoints, trailing-24h
mean basket funding, no lookahead.

- always_on: gross APR 7.37%, net APR 5.26% (taker 5.23%),
  funding $1,755, drag $476, costs $27, 100% time in market.
- exit_k1: gross APR 7.45%, net APR 4.84% (taker 4.69%,
  9bp/transition 4.27%), funding $1,773, drag $460, costs
  $162, 5 exits / 5 re-entries (5 round trips), 96.5% in
  market (6,712 of 6,952 hours). Four of five exits lasted a
  single day — classic whipsaw, as batch 69's sign-flip rate
  predicted.
- exit_k3: gross APR 7.43%, net APR 5.23% (taker 5.18%,
  9bp/transition 5.12%), funding $1,769, drag $470, costs $54,
  1 round trip (out hours 792–888), 98.6% in market.
- exit_k7: never triggered; identical to always-on, net 5.26%.

Verdict: **FAIL** the pre-registered gate — best exit rule
(k=7, by never firing) edged always-on by +0.00pp, far short
of >0.25pp. Honest read: in this climate trailing-24h basket
funding is so rarely negative that there is almost nothing to
dodge (k=1 saved only ~$18 of funding + $16 of drag), while
each round trip costs $27 — churn loses by construction.
Exit discipline would only pay in a climate with long
negative-funding regimes, which this window does not contain;
always-on stands.
