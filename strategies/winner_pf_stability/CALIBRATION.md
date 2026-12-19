# winner_pf_stability — Calibration (batch 70)

## Question
Batches 68/69: wins head-concentrated (top-10 = 63% of net),
losses diffuse. Is the pooled PF ~1.57 stable across the trade
stream, or carried by one lucky stretch (e.g. an early regime
that no longer exists)?

## Gate (pre-registered, haircut 9bp RT, before running)
Rolling windows of 60 closed trades, step 10, exit order.
PASS iff BOTH: (1) >= 70% of rolling windows have PF > 1;
(2) median rolling-window PF >= 1.2. Fails closed if fewer
than 60 trades (no windows).

## Method
Pooled dow+hammer closed trades sorted by exit_t (entry_t
tiebreak). PF = gross wins / |gross losses| per window;
distribution median / p10 / min; share of windows PF > 1;
PF by exit-order quarter (4 contiguous chunks); PF and net
after deleting the top-5 wins (ex-post, diagnostic only).
Taker sensitivity reported, gate on haircut only.

## Limitations
**Overlapping-window dependence**: step 10 < window 60, so
neighbouring windows share 50 of 60 trades. Window PFs are
dependent samples, not independent trials — the share/median
describe smoothness of the stream and carry no binomial
significance. A single bad 60-trade regime would still show
up as a run of sub-1 windows, which is what the gate screens
for. Ex-top-5 deletion is ex-post, not a filter. Quarters are
trade-count quarters, not calendar quarters.

Result: PASS — 90.0% of 30 rolling windows PF > 1 (gate
>=70%), median rolling PF 1.39 (gate >=1.2), p10 1.11, min
0.81; quarters PF 2.09/1.37/1.27/1.65; PF ex-top-5 wins 1.35.
