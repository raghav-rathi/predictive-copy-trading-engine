# Calibration — maker_pullback

## Rules fixed a priori (no PnL tuning)

Every number below was chosen from the mechanism before any
backtest was run. Nothing was adjusted after seeing results.

| Parameter | Value | Why |
|---|---|---|
| Trend filter | close vs EMA(50) | House standard trend filter (same as `hammer`). A pullback trade needs a trend to pull back *within*; without it the VWAP touch is just noise. |
| VWAP | session VWAP, daily reset 00:00 UTC | The standard intraday mean-reversion level. 1h bars give ~24 bars per session — enough for the VWAP to be meaningful, short enough to track the day's value area. Uses `strategies.base.anchored_vwap` (typical price × volume). |
| Setup: touch + close back on trend side | `low <= VWAP` AND `close > VWAP` (longs) | A pullback that touches VWAP. The close-side condition is not a filter — it is what makes the order a *maker* order: a buy limit posted above the current price would cross the market and fill as a taker. |
| Limit price | VWAP at the setup bar's close | The level the pullback touched. Frozen at posting; the order does not chase a moving VWAP. |
| Order validity | 6 bars | A stale limit is a free option for the market. 6 bars (~6 hours) is long enough for a retest, short enough that the setup's information has not decayed. |
| Fill rule | trade-through only (`low < limit` / `high > limit`) | The StratMill result: touch-fill assumes queue priority you do not have and inflates Sharpe ~2.14 → ~0.77. Strict trade-through is the conservative, honest fill model at bar granularity. |
| Target / stop | 2× / 1× ATR(14) from the fill price | 2:1 reward:risk is the standard pullback-trade payoff; 1× ATR stop is one normal bar's range beyond the entry. Both are limit exits (maker). |
| Max hold | 24 bars | One session. A pullback that has not resolved in a day is not a pullback trade any more; exit at the open of bar entry+24. |
| Sizing | $10,000 fixed notional per trade | The batch standard ($10k/coin). Fixed notional — not risk-based — because the entry is a limit order, not a signal the harness sizes. |
| Primary cost model | maker + adverse-selection haircut, 9bp RT | The ledger's graduation model (0.015% maker fee + 0.03% haircut per side). The haircut is Albers et al.'s maker-fill negative drift, booked as a cost. |

## Gate fixed before running

Under the haircut model: PF > 1.2 **and** ≥ 50 trades **and**
expectancy > 15bp/trade at taker costs (the ledger's honest
hurdle — any candidate under ~15bp/trade expectancy at taker
costs is discarded before it is built). The touch-fill run is a
falsification check: if trade-through FAILS the gate while touch
PASSES it, the verdict is FAIL regardless — the edge was a fill
artefact.

## What was NOT tuned

- No parameter was swept (no 1.5×/3× targets, no 12/48-bar
  holds, no 3/12-bar order validity, no EMA(20/100) variants).
- No per-coin rules: the same engine runs on BTC, ETH and HYPE.
- No exit-rule changes after seeing the stop/target counts.
- The touch-vs-trade-through comparison was run as specified
  and reported as measured — including the finding that the two
  are identical on this data (see BACKTEST.md), which was not
  the expected outcome.

## What would count as tuning (and was not done)

Sweeping the target/stop ratio or the hold to lift the target-hit
rate above 33%, shortening the order-validity window to cherry-pick
fill timing, or re-defining the setup (e.g. dropping the close-side
condition) after seeing the result. The strategy FAILED its gate;
the honest response is to record the failure and move on, not to
re-cut the rules until it passes.
