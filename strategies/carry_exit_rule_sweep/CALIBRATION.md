# carry_exit_rule_sweep — Calibration (batch 80)

## Question
Always-on basket carry sits through negative-funding stretches,
paying funding and spot drag while it waits. Does stepping aside
when trailing funding turns negative — and stepping back in when
it recovers — beat staying in, after the trading costs of the
round trips? Prior evidence says churn is the risk: batch 69
found basket funding sign flips ~2.3x/day (median run 4h), so a
hair-trigger exit could whipsaw the book to death.

## Gate (pre-registered, before running)
PASS iff any exit rule (k = 1, 3, or 7) beats always-on net APR
by > 0.25pp, where net APR is after 2%/yr spot drag (charged
only while in market) and 9bp round-trip cost per exit/re-entry
cycle. Threshold fixed before seeing numbers; not retuned
afterwards.

## Method
$30k equal-weight basket (BTC/ETH/HYPE), delta-neutral funding
carry over window t in [1773525600000, 1798552800000)
(2026-03-14T22:00Z to 2026-12-29T14:00Z exclusive), 6,952
aligned funding hours; basket rate = hourly mean across coins.
Baseline: always-on for the whole window. Exit rules: state is
checked at daily checkpoints (every 24h from window start) using
the trailing-24h mean basket funding ending at the checkpoint.
While in market, exit at a checkpoint when the trailing-24h mean
has been < 0 for k consecutive daily checkpoints (k = 1, 3, 7);
while out, re-enter at the first checkpoint where the
trailing-24h mean is > 0. No lookahead: the trailing mean uses
only hours before the checkpoint, and the new state applies from
the checkpoint hour onward. Funding income accrues only while in
market; 2%/yr spot drag accrues only while in market (capital
still committed to the strategy for APR purposes — APR
annualises on the full $30k over the full window, in or out).
Costs (maker-haircut primary): each transition (exit or
re-entry) costs half a round trip, 4.5bp on $30k, so a full
exit+re-entry cycle costs 9bp; initial entry 4.5bp and final
exit 4.5bp if still in at window end, making always-on exactly
one 9bp round trip. Reported per rule: gross APR (funding only),
net APR, round trips (completed exit→re-entry cycles), exits,
re-entries, time-in-market fraction, funding/drag/cost dollars.
Sensitivities: 11bp taker round trip, and a harsher 9bp charged
per transition (double-counting each leg as a full round trip).

## Limitations
Funding-only accounting: no perp/spot basis PnL, no liquidation
or margin modelling, no spot-acquisition frictions beyond the
2%/yr drag; exiting assumes both legs unwind at the bp cost with
no basis slippage, which flatters frequent exits. Daily
checkpoints only — intraday exits are not modelled. While out,
idle capital earns 0 (no T-bill/yield credit), which penalises
exit rules slightly. One ~9.5-month funding climate; k values
are three draws from one path, not independent tests. Same carry
book as prior units — an exit-discipline check, not new alpha,
nothing double-counted.

Result: FAIL — best exit rule (k=7, never triggered) net APR
5.26%, edge +0.00pp over always-on, short of the >0.25pp gate
(k=1 4.84%, k=3 5.23%). See BACKTEST.md (gate above was fixed
first).
