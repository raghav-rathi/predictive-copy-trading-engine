# carry_smoothed_gate — backtest (batch 78)

Window t in [1773525600000, 1798380000000)
(2026-03-14T22:00Z to 2026-12-27T14:00Z exclusive); 6,904 aligned funding hours (6,832 with the
trailing-72h mean defined). Gate: trailing-72h mean basket
funding (hours < t) >= 1.25e-5/hr. Diagnostic only; no
trades, spot leg/costs not modelled.

Basket: ON 764h (11.2% of defined), 11 runs, median 34.0h,
mean 69.5h, p90 146.0h, max 148h. Forward-7d APR conditional
on ON 9.44% vs unconditional 7.41% (whole-window basket APR
7.36%). Per coin: BTC ON 9.3%, 8 runs, median 50.5h, max
239h, fwd APR 9.81% vs 6.31%; ETH ON 15.1%, 5 runs, median
197.0h, max 396h, 9.97% vs 6.26%; HYPE ON 21.2%, 17 runs,
median 54.0h, max 262h, 10.99% vs 9.67%.

Verdict: **FAIL** the pre-registered gate — median basket
ON run 34.0h < 72h, even though the conditional-APR leg
passed (9.44% >= 7.41%). Honest read: smoothing fixes the
batch-77 pathology directionally (1h -> 34h median
persistence, and ON genuinely predicts richer forward
funding on every coin), but a typical basket ON episode is
still ~1.4 days, so entry/exit churn around a 72h-scale
gate would recur ~11x per 9.5 months with half the episodes
under 34h. ETH alone clears both legs; that is a sensitivity
observation, not a licence to re-specify the basket gate
post hoc. The gated book's actual economics (with min-hold
and a <0 exit, which keep it deployed far longer than ON
episodes) are measured in carry_always_on_vs_gated.
