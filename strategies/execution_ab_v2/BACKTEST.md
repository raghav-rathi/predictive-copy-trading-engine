# Backtest results — execution A/B v2 (batch 59)

Window: t in [1773525600000, 1796738400000) = 2026-03-14 22:00 UTC
→ 2026-12-08 14:00 UTC. Hyperliquid 1h BTC/ETH/HYPE,
`data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6,448 bars,
HYPE 6,446). $10k start per coin, funding OFF. Each strategy
keeps its own indicators, signals, risk config and WARMUP;
only fee/slippage are overridden per cost model. No parameter
tuning to PnL. Backtests are deterministic — the runner was
executed three times and the numbers below reproduced exactly
every time; only the latency samples differ between runs.

Cost models: **taker** 11bp RT (0.045% fee + 0.01% slip/side),
**maker-naive** 3bp RT (0.015% fee, no slip), **maker-haircut**
9bp RT (0.015% fee + 3bp/side adverse-selection haircut —
the graduation model), **sensitivity** 7bp RT (haircut 2bp/side).

## Combined results (3 coins, $30k start)

| Strategy | Model | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|---|
| day_of_week_effect | taker 11bp | 228 | 43.9 | +6,166.41 | 8,178.18 | 2,011.77 | 1.56 | 2.02 | −5.3% |
| day_of_week_effect | maker-naive 3bp | 228 | 44.3 | +7,792.80 | 8,354.62 | 561.82 | 1.75 | 2.50 | −4.8% |
| day_of_week_effect | maker-haircut 9bp | 228 | 43.9 | +6,565.85 | 8,221.59 | 1,655.74 | 1.61 | 2.14 | −5.1% |
| day_of_week_effect | haircut-2bp 7bp | 228 | 43.9 | +6,970.02 | 8,265.46 | 1,295.44 | 1.65 | 2.26 | −5.0% |
| hammer | taker 11bp | 119 | 42.0 | +3,505.18 | 4,596.26 | 1,091.08 | 1.55 | 1.81 | −4.0% |
| hammer | maker-naive 3bp | 119 | 43.7 | +4,341.03 | 4,642.50 | 301.47 | 1.72 | 2.23 | −3.5% |
| hammer | maker-haircut 9bp | 119 | 42.0 | +3,712.15 | 4,607.76 | 895.61 | 1.59 | 1.91 | −3.9% |
| hammer | haircut-2bp 7bp | 119 | 43.7 | +3,920.44 | 4,619.30 | 698.86 | 1.63 | 2.02 | −3.7% |
| pmo_price_momentum | taker 11bp | 1,082 | 33.4 | −1,235.14 | 7,244.08 | 8,479.22 | 0.97 | −0.18 | −15.9% |
| pmo_price_momentum | maker-naive 3bp | 1,082 | 35.8 | +5,083.19 | 7,667.06 | 2,583.88 | 1.10 | 1.14 | −11.0% |
| pmo_price_momentum | maker-haircut 9bp | 1,082 | 33.8 | +217.48 | 7,346.71 | 7,129.22 | 1.00 | 0.15 | −13.9% |
| pmo_price_momentum | haircut-2bp 7bp | 1,082 | 34.3 | +1,751.41 | 7,451.39 | 5,699.99 | 1.04 | 0.47 | −12.5% |

Expectancy (net/trade) under the haircut model: dow +$28.80,
hammer +$31.19, pmo +$0.20.

## Graduation

| Strategy | Haircut net | Verdict |
|---|---|---|
| day_of_week_effect | +$6,565.85 | **GRADUATE** |
| hammer | +$3,712.15 | **GRADUATE** |
| pmo_price_momentum | +$217.48 | **GRADUATE*** (marginal — see below) |

## Per-coin splits (maker-haircut model — the decision model)

### day_of_week_effect — all 3 coins green

| Coin | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|
| BTC | 76 | 39.5 | +1,462.73 | 2,183.50 | 720.77 | 1.39 | 1.27 | −12.6% |
| ETH | 76 | 52.6 | +3,535.59 | 4,131.11 | 595.52 | 2.07 | 2.69 | −7.5% |
| HYPE | 76 | 39.5 | +1,567.52 | 1,906.98 | 339.46 | 1.41 | 1.51 | −8.3% |

### hammer — all 3 coins green, ETH-driven

| Coin | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|
| BTC | 37 | 37.8 | +254.66 | 594.18 | 339.51 | 1.12 | 0.37 | −6.4% |
| ETH | 41 | 43.9 | +2,695.32 | 3,067.92 | 372.61 | 2.20 | 2.12 | −5.9% |
| HYPE | 41 | 43.9 | +762.16 | 945.66 | 183.49 | 1.39 | 0.90 | −7.3% |

### pmo_price_momentum — HYPE-carried, BTC/ETH negative

| Coin | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD |
|---|---|---|---|---|---|---|---|---|
| BTC | 353 | 32.6 | −2,374.65 | 625.40 | 3,000.06 | 0.85 | −1.24 | −31.8% |
| ETH | 370 | 31.4 | −1,413.61 | 866.74 | 2,280.35 | 0.91 | −0.60 | −26.9% |
| HYPE | 359 | 37.6 | +4,005.75 | 5,854.56 | 1,848.81 | 1.23 | 1.81 | −16.0% |

## What changed vs batch 57 (window ending 2026-12-06)

The window grew by 48 bars (Dec 6 14:00 → Dec 8 14:00 UTC).
Batch 57's numbers are the comparison point — same models,
same harness, only the window differs.

| Strategy | Trades 57 → 59 | Haircut net 57 → 59 | Δ net |
|---|---|---|---|
| day_of_week_effect | 225 → 228 (+3) | $6,667.42 → $6,565.85 | −$101.57 |
| hammer | 119 → 119 (+0) | $3,712.15 → $3,712.15 | $0.00 |
| pmo_price_momentum | 1,075 → 1,082 (+7) | $42.86 → $217.48 | +$174.62 |

- **dow +3 trades**: one Monday-long leg per coin, entered
  Sunday Dec 6 23:00 UTC and exited Monday Dec 7 23:00 UTC.
  The leg lost ~$102 combined — the Dec 7 session gave back
  part of the edge. The strategy still clears the haircut by
  $6.5k; the verdict does not hinge on the new leg.
- **hammer +0 trades, identical to the cent**: no hammer
  pattern fired on any coin Dec 6–8. Hammer fires ~0.44
  trades/day across the three coins, so a two-day gap with
  zero signals is unremarkable (P ≈ 0.4). The identical
  numbers are therefore expected: same trade set, same
  window prefix. This is a re-confirmation of the batch-57
  result on unchanged data, not new evidence — the next
  informative hammer print needs a window with new trades.
- **pmo +7 trades**: haircut net $43 → $217. Still PF 1.00,
  expectancy $0.20/trade. The move is noise around breakeven.

## Reading the results honestly

- **dow** is the strongest of the three on the fresh window:
  all coins green under every model including taker (+$6,166
  at 11bp), PF 1.61, Sharpe 2.14 under the haircut. The edge
  is real-looking at this sample size but still a hypothesis
  until a true out-of-sample forward window — same caveat as
  the ledger's winners registry.
- **hammer** survives the haircut comfortably (+$3,712 on
  119 trades) but adds no new evidence this batch: zero new
  trades. Its graduation stands on the batch-57 window.
- **pmo** is a marginal pass by the letter of the rule only.
  PF 1.00 and $0.20/trade expectancy under the haircut, and
  the 2bp sensitivity flips it to +$1,751 — its verdict is
  entirely a calibration artifact (see CALIBRATION.md). It is
  also HYPE-carried: BTC/ETH are negative under every model
  except naive. Treat as breakeven, not as a graduate with
  margin. If the forward-paper bar is "survives the haircut
  with margin", pmo does not clear it.
- **Cost ladder**: each 2bp of round-trip cost is worth ~$400
  to dow, ~$208 to hammer, and ~$1,500 to pmo over this
  window — pmo's 1,082 trades make it the most cost-sensitive
  by far, which is why its verdict flips with the haircut.

## Latency (measured 2026-12-08)

REST POST `https://api.hyperliquid.xyz/info` (type allMids),
n=20, final run: min 286.6, **median 528.9**, p95 681.2,
mean 523.4, max 771.1 ms. Two earlier runs the same day:
median 517.7 / p95 851.4 and median 542.6 / p95 718.7.
Batch 57 (n=10, Dec 6): median 436.6 / p95 532.0. All four
snapshots sit in the same ~0.4–0.9s band; single-day numbers
are noisy and any claim finer than that would be false
precision.

WebSocket `wss://api.hyperliquid.xyz/ws`, allMids + trades
BTC/ETH/HYPE, ~60s, subscribe-only, no orders (final run;
two earlier runs in CALIBRATION.md):

- subscribe → first message: **257.1 ms** (earlier runs
  105.7 / 128.4 ms)
- subscribe → first trade: **274.3 ms** (earlier 197.5 /
  240.8 ms)
- 257 messages received, 248 with server timestamps (all
  trades; allMids carries no server timestamp — see below)
- trades server→receipt delay, raw: min −522.9,
  **median −350.1**, p95 +37.7, mean −168.3, max +20,819.8 ms
- same, skew-corrected (+0.843s clock skew): min +320.3,
  **median +493.2**, p95 +880.9, mean +674.9, max +21,663.0 ms
- late-delivery tail: **3/248 trades (1.2%) arrived >2s**
  after their server timestamp, max 21.7s

Interpretation (see CALIBRATION.md for the full reasoning):
the raw delay is negative because this VM's clock lags
Hyperliquid's by ~0.4–0.8s; the skew correction itself
carries ±0.5s of Date-header granularity, and across three
runs the corrected median swung from −294ms to +493ms while
the raw median stayed in a tight −350..−493ms band. The
defensible claim is therefore "sub-second, effectively
real-time for ~99% of trades", not a precise millisecond
figure. The clean, clock-free numbers are subscribe →
first message (~106–257ms) and → first trade (~198–274ms).
The binding latency for this machine remains the REST RTT
(~0.5s median), not WS propagation. A ~1% tail of trades
arrives seconds late — relevant for any copy logic that
assumes timely delivery, irrelevant at 1h-bar horizons.

## Limitations

- Same as batch 57: the haircut models adverse selection
  only. Queue position, partial fills, non-fill opportunity
  cost, and funding are all unmodelled. Funding OFF means
  shorts are not credited the funding they would earn in
  reality; the haircut verdicts would soften slightly for
  short-heavy legs if it were on.
- The hammer re-confirmation adds no new trades; the dow
  re-confirmation adds exactly one leg per coin. Two days of
  fresh data is a thin out-of-sample slice — the graduation
  verdicts rest mostly on the batch-57 window, re-checked
  rather than re-proven here.
- WS latency is a single 60s snapshot per run (three runs
  total), not a 7-day distribution. See the 7-day plan in
  `latency.seven_day_plan()` / CALIBRATION.md.
- `allMids` delay is unmeasurable from server timestamps:
  the messages carry no `time` field (verified by a 30s
  diagnostic capture: 3 allMids messages, none with a
  timestamp). It is reported as null in `results.json`, not
  as zero.
