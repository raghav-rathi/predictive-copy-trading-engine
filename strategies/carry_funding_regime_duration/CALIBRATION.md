# carry_funding_regime_duration — Calibration (batch 77)

## Question
Carry v2 (ledger) enters when hourly funding exceeds
0.0025%/hr and holds a 7-day minimum. That design assumes
above-gate funding regimes persist long enough to amortise
entry/exit costs. How long do above-gate runs actually
last, per coin and for the equal-weight basket?

## Gate (pre-registered, before running)
PASS iff the basket (mean hourly rate across BTC/ETH/HYPE)
median run length above the 2.5e-5/hr gate is >= 24h.
PASS supports the persistence premise behind a 24h-scale
entry gate. FAIL means typical above-gate episodes are
shorter than a day and the entry rule would mostly chase
noise / pay costs for brief regimes. Threshold fixed
before any batch-77 run; not tuned after.

## Method
Hourly funding, window t in [1773525600000, 1798293600000)
(2026-03-14T22:00Z to 2026-12-26T14:00Z exclusive), aligned
on common timestamps. Gate rate 2.5e-5/hr (0.0025%/hr).
Per coin and basket: runs of consecutive hours with
rate > gate (runs also break on any time gap > 1h), run
count, run-length median/mean/p90/max, share of hours
above gate, P(run >= 24h), P(run >= 168h) (7-day minimum
hold), implied entries/year entering at each run start.
Same run statistics briefly for negative regimes
(rate < 0). Funding-regime diagnostic only; no trades,
spot leg/costs not modelled.

## Limitations
Run lengths are censored at window edges (first/last runs
may extend beyond). Basket mean can stay above gate while
individual coins dip below, so basket persistence flatters
a per-coin book. One ~9.4-month regime; persistence in a
different funding climate may differ. Entries/year assumes
entering every run start with no minimum-hold suppression,
so it overstates turnover under the actual 7-day rule.

Result: FAIL — basket median above-gate run 1.0h vs >= 24h. See BACKTEST.md (gate above
was fixed first).
