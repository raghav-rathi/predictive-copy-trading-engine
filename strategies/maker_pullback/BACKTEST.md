# Backtest — maker_pullback

Window: `t in [1773525600000, 1796824800000)` = 2026-03-14 22:00 UTC
→ 2026-12-09 14:00 UTC. Local candle cache
`data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6,472 bars, HYPE
6,470). $10,000 fixed notional per trade, $10k start equity per
coin. Limit-order simulation in `engine.py` (the shared harness
cannot model limit fills). Runner:
`python3 strategies/maker_pullback/run_maker_pullback.py`.

## Trade-through fills (headline mode)

### Per coin — haircut model (9bp RT, primary)

| Coin | Posted | Filled | Expired | Fill rate | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD% | Expectancy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 566 | 417 | 148 | 73.7% | 417 | 33.6 | −2,596.29 | 1,155.39 | 3,751.68 | 0.87 | −0.95 | −54.4% | −$6.23 (−6.2bp) |
| ETH | 563 | 400 | 162 | 71.0% | 400 | 30.2 | −6,460.07 | −2,859.56 | 3,600.52 | 0.73 | −2.00 | −71.1% | −$16.15 (−16.2bp) |
| HYPE | 546 | 404 | 141 | 74.0% | 404 | 34.4 | −3,369.66 | 265.84 | 3,635.51 | 0.91 | −0.70 | −58.0% | −$8.34 (−8.3bp) |
| **Combined** | **1,675** | **1,221** | **451** | **72.9%** | **1,221** | **32.8** | **−12,426.03** | **−1,438.33** | **10,987.70** | **0.84** | **−1.91** | **−54.7%** | **−$10.18 (−10.2bp)** |

### Combined — all three cost models

| Model | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Expectancy |
|---|---|---|---|---|---|---|---|
| haircut (9bp RT, primary) | 1,221 | 32.8 | −12,426.03 | −1,438.33 | 10,987.70 | 0.84 | −$10.18 (−10.2bp) |
| taker (11bp RT) | 1,221 | 32.7 | −14,867.74 | −1,438.33 | 13,429.41 | 0.82 | −$12.18 (−12.2bp) |
| naive (3bp RT) | 1,221 | 32.8 | −5,100.90 | −1,438.33 | 3,662.57 | 0.93 | −$4.18 (−4.2bp) |

Sharpe / maxDD are haircut-model only (the equity curve is built
on haircut nets); the other models report net/gross/fees/PF/WR/
expectancy.

### Exit reasons (combined, 1,221 trades)

| Reason | Count | Share |
|---|---|---|
| stop (1× ATR) | 812 | 66.5% |
| target (2× ATR) | 376 | 30.8% |
| max_hold (24 bars) | 33 | 2.7% |

Mean hold 5.8 bars. A 2:1 target/stop needs a ~33.3% target-hit
rate to break even gross; the strategy hits 30.8%.

### Gross by side (combined)

| Side | Trades | Gross $ |
|---|---|---|
| long | 588 | −2,161.87 |
| short | 633 | 723.53 |

Shorts are the less-bad side (+$724 gross) but still lose after
fees; longs lose gross on all three coins.

## Touch-fill comparison (falsification check)

| Mode | Posted | Filled | Trades | Net (haircut) $ | PF | Expectancy (taker) |
|---|---|---|---|---|---|---|
| trade-through | 1,675 | 1,221 | 1,221 | −12,426.03 | 0.84 | −12.2bp |
| touch | 1,675 | 1,221 | 1,221 | −12,426.03 | 0.84 | −12.2bp |

**Identical to the dollar.** Zero bars in the 19,414-bar dataset
have a low exactly equal to VWAP, so no touch-only fill ever
occurs — with float 1h prices, the touch-vs-trade-through
distinction is untestable at this granularity. The StratMill
inflation mechanism is real at tick level, but this backtest
cannot separate the two modes; the failure is on the merits
(negative gross), not a fill artefact. A tick-level replay would
be needed to measure the touch-fill gap — and given the gross is
negative, there is no edge for a fill artefact to be hiding.

## Gate

| Condition | Required | Measured | Pass? |
|---|---|---|---|
| PF (haircut) | > 1.2 | 0.84 | No |
| Trades | ≥ 50 | 1,221 | Yes |
| Expectancy at taker costs | > 15bp/trade | −12.2bp | No |

**Verdict: FAIL.** The touch mode also fails the gate, so the
`fill_artefact` flag is False — but that is the vacuous kind of
False (both modes are the same run, not two independent
measurements).

## Verdict — FAIL, and it is not a fee story

- Gross is **negative (−$1,438.33)** before any cost model is
  applied. Even the naive 3bp maker-fee-only model loses
  −$5,100.90 (PF 0.93). No cost model rescues this.
- The mechanism fails where it should win: the pullback-to-VWAP
  retest does not reverse to +2 ATR often enough (30.8% vs the
  33.3% break-even). On 1h crypto bars, a dip through VWAP more
  often keeps going (66.5% stop rate) than snaps back. The
  session VWAP is a level the market walks through, not a floor
  it respects at this horizon.
- The fill rate (72.9%) is healthy for a maker strategy — the
  orders do get filled, at the limit price, without chasing.
  The problem is what happens after the fill, not the fill
  itself. That is the useful negative result: maker execution
  cannot save entries with negative gross expectancy.
- Drawdown is severe (−54.7% combined, −71.1% on ETH): 1,221
  trades at −10.2bp expectancy compound into a slow bleed, not
  a single event. Nothing here survives to forward paper.

## Limitations

- Bar-granularity fill simulation: intrabar order is unknown
  (stop checked before target on same-bar trade-throughs, a
  conservative choice); the fill price is the limit price with
  no queue-position modelling — at tick level the realised fill
  rate would be lower than 72.9% and the adverse-selection
  haircut larger than 3bp/side.
- The touch-vs-trade-through check is vacuous on float 1h data
  (zero exact-touch bars); the StratMill effect is untested here.
- VWAP is computed from 1h typical price × volume, not tick
  VWAP — the session level is approximate.
- One fixed rule set, no variants run: the failure is recorded
  as-is rather than re-cut (see CALIBRATION.md).
