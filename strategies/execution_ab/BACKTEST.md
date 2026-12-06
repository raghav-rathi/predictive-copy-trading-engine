# Execution A/B — Backtest

Window: t in [1773525600000, 1796565600000) =
2026-03-14 22:00 UTC → 2026-12-06 14:00 UTC.
Bar counts used: BTC 6400, ETH 6400, HYPE 6398.
Standard directional harness, $10,000 start per coin, each
strategy's own risk layer (see `ab.py`), funding OFF.
Cost models: taker 11bp RT, maker-naive 3bp RT,
maker-haircut 9bp RT, sensitivity haircut-2bp 7bp RT.
Run: `python3 strategies/execution_ab/run_backtest.py`
(2026-12-06).

## Results — combined (3 coins, $30k start)

| Strategy | Cost model | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|---|
| day_of_week_effect | taker 11bp | 225 | 44.0% | +6,269.26 | 8,270.11 | 2,000.85 | 1.58 | 2.06 | −5.3% |
| day_of_week_effect | maker-naive 3bp | 225 | 44.4% | +7,890.29 | 8,449.00 | 558.71 | 1.77 | 2.54 | −4.8% |
| day_of_week_effect | maker-haircut 9bp | 225 | 44.0% | +6,667.42 | 8,314.12 | 1,646.71 | 1.62 | 2.18 | −5.1% |
| day_of_week_effect | haircut-2bp sens. 7bp | 225 | 44.0% | +7,070.27 | 8,358.61 | 1,288.33 | 1.67 | 2.30 | −5.0% |
| hammer | taker 11bp | 119 | 42.0% | +3,505.18 | 4,596.26 | 1,091.08 | 1.55 | 1.84 | −4.0% |
| hammer | maker-naive 3bp | 119 | 43.7% | +4,341.03 | 4,642.50 | 301.47 | 1.72 | 2.26 | −3.5% |
| hammer | maker-haircut 9bp | 119 | 42.0% | +3,712.15 | 4,607.76 | 895.61 | 1.59 | 1.95 | −3.9% |
| hammer | haircut-2bp sens. 7bp | 119 | 43.7% | +3,920.44 | 4,619.30 | 698.86 | 1.63 | 2.05 | −3.7% |
| pmo_price_momentum | taker 11bp | 1075 | 33.2% | −1,399.26 | 7,061.62 | 8,460.88 | 0.97 | −0.17 | −15.9% |
| pmo_price_momentum | maker-naive 3bp | 1075 | 35.6% | +4,873.24 | 7,451.17 | 2,577.93 | 1.10 | 1.15 | −11.0% |
| pmo_price_momentum | maker-haircut 9bp | 1075 | 33.7% | **+42.86** | 7,156.43 | 7,113.57 | 1.00 | 0.15 | −13.9% |
| pmo_price_momentum | haircut-2bp sens. 7bp | 1075 | 34.1% | +1,565.67 | 7,252.94 | 5,687.27 | 1.03 | 0.48 | −12.5% |

## Graduation verdicts

Rule: graduate to forward paper only if net > 0 under
maker_haircut (3bp/side).

| Strategy | Haircut net $ | Verdict |
|---|---|---|
| day_of_week_effect | +6,667.42 | **GRADUATE** |
| hammer | +3,712.15 | **GRADUATE** |
| pmo_price_momentum | +42.86 | **GRADUATE*** — marginal, see below |

## Per-coin splits

### day_of_week_effect (225 trades, 75/coin)

| Coin | Model | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|---|
| BTC | taker | 75 | 40.0% | +1,310.88 | 2,182.00 | 871.12 | 1.35 | 1.16 | −13.4% |
| ETH | taker | 75 | 52.0% | +3,351.17 | 4,070.61 | 719.44 | 2.00 | 2.58 | −8.0% |
| HYPE | taker | 75 | 40.0% | +1,607.21 | 2,017.50 | 410.29 | 1.43 | 1.56 | −8.4% |
| BTC | maker-haircut | 75 | 40.0% | +1,482.89 | 2,200.88 | 718.00 | 1.40 | 1.30 | −12.6% |
| ETH | maker-haircut | 75 | 52.0% | +3,497.54 | 4,089.39 | 591.85 | 2.06 | 2.68 | −7.5% |
| HYPE | maker-haircut | 75 | 40.0% | +1,686.99 | 2,023.85 | 336.86 | 1.46 | 1.63 | −8.3% |

All three coins green under every model. ETH carries the
book (Thursday shorts + Monday longs both work there).

### hammer (119 trades)

| Coin | Model | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|---|
| BTC | taker | 37 | 37.8% | +181.15 | 594.66 | 413.51 | 1.08 | 0.28 | −6.6% |
| ETH | taker | 41 | 43.9% | +2,602.89 | 3,056.61 | 453.72 | 2.14 | 2.06 | −6.0% |
| HYPE | taker | 41 | 43.9% | +721.14 | 944.99 | 223.85 | 1.37 | 0.91 | −7.5% |
| BTC | maker-haircut | 37 | 37.8% | +254.66 | 594.18 | 339.51 | 1.12 | 0.37 | −6.4% |
| ETH | maker-haircut | 41 | 43.9% | +2,695.32 | 3,067.92 | 372.61 | 2.20 | 2.13 | −5.9% |
| HYPE | maker-haircut | 41 | 43.9% | +762.16 | 945.66 | 183.49 | 1.39 | 0.96 | −7.3% |

All three coins green under every model, but BTC is thin
(PF 1.08–1.12, Sharpe 0.28–0.37): the hammer edge is
ETH-driven, as in batch 52.

### pmo_price_momentum (1075 trades)

| Coin | Model | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|---|
| BTC | taker | 351 | 32.2% | −2,874.80 | 667.01 | 3,541.81 | 0.81 | −1.56 | −36.0% |
| ETH | taker | 369 | 30.6% | −1,989.15 | 722.60 | 2,711.75 | 0.87 | −0.90 | −28.1% |
| HYPE | taker | 355 | 36.9% | +3,464.68 | 5,672.01 | 2,207.32 | 1.20 | 1.65 | −16.6% |
| BTC | maker-haircut | 351 | 32.5% | −2,347.25 | 649.59 | 2,996.84 | 0.85 | −1.20 | −31.8% |
| ETH | maker-haircut | 369 | 31.2% | −1,525.94 | 753.13 | 2,279.07 | 0.90 | −0.63 | −26.9% |
| HYPE | maker-haircut | 355 | 37.5% | +3,916.05 | 5,753.71 | 1,837.66 | 1.22 | 1.81 | −16.0% |

HYPE carries the strategy in every model; BTC/ETH are
negative even under maker-naive. The combined haircut
pass (+$42.86) is HYPE (+$3,916.05) minus BTC/ETH
(−$3,873.19).

## Latency — this VM to the Hyperliquid public API

Method: 10× REST POST to `https://api.hyperliquid.xyz/info`
(`{"type": "allMids"}`), `time.perf_counter()` around
`urllib.request.urlopen`, one fresh connection per request.

Runner's measurement (during the backtest run, 2026-12-06):

| n | min | median | p95 | mean | max |
|---|---|---|---|---|---|
| 10 | 363.8 ms | 436.6 ms | 532.0 ms | 443.4 ms | 583.4 ms |

Raw samples (ms): 445.5, 458.3, 458.1, 423.0, 583.4, 389.6,
469.2, 415.0, 427.7, 363.8.

An earlier manual probe the same morning (same method, 10
samples) read slower: min 584.7, median 655.4, p95 840.0,
mean 688.8, max 864.7 ms. The two snapshots differ by ~50%,
so treat any single 10-sample run as a rough snapshot, not a
stable number — the 7-day plan in `CALIBRATION.md` exists
for exactly this reason. Either way, this VM's REST RTT is
~0.4–0.9s, consistent with the ledger's "150–900ms
order-to-fill" range: far too slow for millisecond races,
fine for the seconds-to-days horizons these strategies trade
on (1h bars, holds of 24–120 bars).

WebSocket ack timing: NOT measured (deferred — see
`CALIBRATION.md`).

## Reading the result

1. **Execution cost is the whole story for pmo, again.**
   Taker −$1,399 → haircut +$43 → naive +$4,873. The signal
   is roughly breakeven (gross +$7,062 on 1,075 trades =
   ~$6.57/trade gross, ~9.2bp/trade on ~$7.2k mean notional);
   only the fee model decides the sign. The haircut verdict
   is a coin flip: +$43 is 0.04% of the $30k start and
   $0.04/trade expectancy.
2. **The two registry winners are robust to the haircut.**
   day_of_week_effect gains +$398 moving taker → haircut
   (+$1,621 to naive); hammer gains +$207 (+$836 to naive).
   Both stay green on all three coins under the haircut, and
   both stay green at the 2bp sensitivity too. Their edge is
   ~$28–31/trade net under the haircut — an order of
   magnitude above pmo's $0.04. The structural reason: the
   winners' gross edge is ~45–46bp/trade (dow $36.76/trade
   on ~$8.1k mean notional; hammer $38.62/trade on ~$8.3k),
   versus pmo's ~9.2bp/trade. A 9bp round-trip cost leaves
   the winners ~36bp of headroom and pmo essentially none.
3. **Gross is not exactly constant across cost models.**
   Trade counts are identical per strategy (225 / 119 /
   1075), but gross moves by ~$100–400 between models
   because position sizing is equity-dependent: a cheaper
   model leaves more equity, so later trades are slightly
   larger. Win% also moves a touch because wins/losses are
   judged on net PnL, and near-breakeven trades flip sign
   when fees change. Both effects are harness mechanics, not
   signal differences.
4. **Window-difference note.** These numbers are on the
   window ending Dec 6, 14:00 UTC. The strategies' own batch
   records used shorter windows: day_of_week_effect batch 49
   ended Nov 28 (+$5,064 on 219 trades); hammer batch 52
   ended Dec 1 (+$3,665 on 116 trades); pmo batch 56 ended
   Dec 5 (−$1,462 on 1,074 trades). The taker re-runs here
   are consistent with those records: dow +$6,269 on 225
   trades (6 more trades, +$1,205 from the extra 8 days);
   hammer +$3,505 on 119 trades (3 more trades, −$160);
   pmo −$1,399 on 1,075 trades (1 more trade, +$63; per-coin
   BTC −$2,874.80 and ETH −$1,989.15 match batch 56 to the
   cent, HYPE +$3,464.68 vs +$3,401.93 on the extra day).
   Do not compare the haircut/naive columns to the batch
   records — those records are taker-only.

## Verdict

- **day_of_week_effect: GRADUATE** — +$6,667 under the
  haircut, all coins green, PF 1.62, Sharpe 2.18.
- **hammer: GRADUATE** — +$3,712 under the haircut, all
  coins green, PF 1.59, Sharpe 1.95. BTC leg is thin (PF
  1.12); the edge is ETH-driven.
- **pmo_price_momentum: GRADUATE\* (marginal)** — passes
  the written rule (+$42.86 > 0) but is effectively
  breakeven under the haircut (PF 1.00, expectancy
  $0.04/trade, Sharpe 0.15) and loses on BTC/ETH in every
  model. Forward paper, if it goes, should be HYPE-only or
  not at all — and the 2bp sensitivity (+$1,566) shows how
  violently the verdict swings with the calibration. Do not
  treat this as a robust graduate.

## Limitations

- Single window (Mar 14 – Dec 6, 2026), three coins, no
  walk-forward validation. The registry winners are still
  hypotheses until a true out-of-sample forward window
  confirms them — graduation here means "go to forward
  paper", not "proven edge".
- The haircut is a model, not a measurement: no live maker
  fills were observed. The 2bp sensitivity is the hedge
  against miscalibration, not a substitute for real fills.
- Maker fills are assumed at the touch with no queue
  position, no partial fills, no non-fill risk. A real
  post-only order on a 1h signal may simply not fill — the
  naive model in particular assumes away the fill problem.
- Funding OFF; shorts earn funding in reality, which would
  soften the short legs slightly.
- Latency is a 10-sample REST snapshot (plus one earlier
  probe); WS ack timing unmeasured.
- No parameter was tuned to PnL; the strategies are imported
  unchanged from their own directories.
