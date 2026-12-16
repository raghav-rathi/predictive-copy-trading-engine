# carry_funding_autocorrelation — calibration (batch 67, pre-registered)

Question: is hourly funding persistent enough that observing
positive funding today carries information about funding a
day later? The carry program (carry_deployment batch 62,
carry_coin_concentration batch 66) collects funding
always-on; the ledger's carry direction says "enter on
funding persistence". This unit measures the persistence
itself instead of assuming it.

Method: per coin (BTC/ETH/HYPE), hourly `funding_rate` from
`data/funding/{coin}_1h.csv`, bound to t in
[1773525600000, 1797429600000) (6,640h, 2026-03-14T22:00Z
to 2026-12-16T14:00Z exclusive); cache rows outside the
window are excluded. Pearson autocorrelation of the rate at
lags 1/6/24/72/168h; 24h sign persistence
P(rate>0 at t+24 | rate>0 at t), with the negative-side
analogue and the unconditional positive share reported for
context; mean funding APR = mean hourly rate x 8760 (gross,
on notional, before any costs). Pairs are formed on the
exact hourly grid — a pair counts only when both timestamps
are present exactly `lag` hours apart, so cache gaps never
shorten a lag. This is a measurement, not a trade book: no
entries, no cost model, no PnL. Cost context lives in the
deployment units (11bp maker round trip once, spot-drag
scenarios).

Gate (fixed before running): PASS only if lag-24
autocorrelation > 0.3 for at least 2 of 3 coins AND 24h
sign persistence > 0.6 for at least 2 of 3 coins. Rationale:
0.3 at a full day's lag is material persistence, not
microstructure stickiness (lag-1 will be high almost by
construction of hourly funding); sign persistence > 0.6
means a positive-funding entry is more likely than not to
still be collecting a day later. The 2-of-3 rule lets one
coin (historically HYPE, the highest-paying and most
volatile) fail without killing the premise for the majors.

Limitations: persistence is not profitability — a persistent
but small mean rate still loses to spot drag; sign
persistence must be read against the unconditional positive
share, not 0.5; overlapping lag pairs are not independent
samples, so no significance claim; one window, one regime.
