# Cross-Sectional Momentum Rotation (Jegadeesh & Titman 1993)

3-asset cross-sectional momentum rotation on BTC / ETH / HYPE:
buy the strongest recent winner, short the weakest recent
loser, and rotate whenever the ranking changes.

## Mechanism

Jegadeesh & Titman (1993) showed that buying past winners
and selling past losers earns positive returns over 3–12
month horizons in equities. Here the idea is ported to
hourly crypto on a 3-coin universe:

1. **Formation return.** For each coin, the trailing 72-bar
   return **skipping the most recent 24 bars** (the J-T
   "skip a period", adapted to hourly bars):
   `mom[i] = c[i-24] / c[i-96] - 1`, computed from log closes.
   With the shipped defaults the return covers a 3-day window
   ending one day ago, so a jump inside the skipped 24 bars
   cannot change today's momentum.
2. **Rank.** The 3 coins are ranked each bar (rank 1 = highest
   momentum, rank 3 = lowest). Ranks are aligned on the bar
   timestamp `t`, not row position (HYPE's cache starts 2 bars
   after BTC/ETH).
3. **Rotate on rank changes.** LONG the rank-1 coin when its
   momentum is positive; SHORT the rank-3 coin when its
   momentum is negative. Exit a position the moment its coin
   loses the rank. Rebalancing is event-driven on rank changes,
   not calendar-based.

## Exact rules

Per coin, per bar `i` (columns `mom72`, `mom_rank` from
`indicators.py`):

| Signal | Rule |
|---|---|
| `long_entry` | `mom_rank` becomes 1 on this bar AND `mom72 > 0` |
| `short_entry` | `mom_rank` becomes 3 on this bar AND `mom72 < 0` |
| `long_exit` | `mom_rank != 1` |
| `short_exit` | `mom_rank != 3` |

"Becomes" = the rank differs from the prior bar's rank, or
the first bar on which the rank is valid (rank appearing out
of NaN counts as a change). A coin whose rank matches its
tie-break position never "becomes" that rank — see
CALIBRATION.md. Ties are broken deterministically by coin
order (BTC, ETH, HYPE).

## Parameters

| Parameter | Value | Notes |
|---|---|---|
| Formation | 72 bars | 3 days of hourly bars |
| Skip | 24 bars | 1 day; J-T skip-a-period |
| Stop | 2xATR(14) | house standard |
| Trail | 3xATR(14) | chandelier |
| Max hold | 168 bars | 7 days |
| Risk / trade | 1% equity | 3x leverage cap |
| Fee + slippage | 0.045% + 0.01% per side | Hyperliquid base |
| Warmup | 120 bars | mom first valid at bar 96 |

## Multi-coin contract

This strategy is **multi-coin**: `indicators.add_indicators_multi`
and `signals.add_signals_multi` take/return a dict of coin ->
DataFrame, and `__init__.py` registers those multi functions
as the SPEC's `add_indicators` / `add_signals`. The pinned-window
single-coin driver cannot run this slug; `run_backtest.py` is
the source of truth (it loads all 3 coins, runs the multi-coin
pipeline, then `strategies.backtest.run_backtest` per coin with
$10k start equity each, funding off).

## Sources

- Jegadeesh, N. & Titman, S., "Returns to Buying Winners and
  Selling Losers: Implications for Stock Market Efficiency",
  *Journal of Finance* 48(1), 65–91 (1993) —
  https://doi.org/10.1111/j.1540-6261.1993.tb04702.x
- Review: https://foxholm.com/q/research/jegadeesh-titman-momentum/

## Usage

From the repo root:

```bash
python3 -m unittest strategies.cross_sectional_momentum.test_cross_sectional_momentum -v
python3 strategies/cross_sectional_momentum/run_backtest.py
```

## Honest caveats

- **3 assets is a coarse cross-section.** J-T ranked hundreds
  of stocks; with 3 coins the "winner" and "loser" are just the
  top and bottom of a tiny set, and the ranks churn on small
  momentum differences. The backtest (BACKTEST.md) is a loser:
  combined -$4,383 on 616 trades, PF 0.75.
- The skip-a-period exists in J-T to dodge bid-ask bounce and
  short-term reversal; on hourly crypto its main effect is to
  lag the signal by a day.
- Ranks are computed from closes only; no volume, funding, or
  volatility adjustment.
