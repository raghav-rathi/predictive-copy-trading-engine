# Backtest — cascade_standaside

Window: `t in [1773525600000, 1796565600000)` = 2026-03-14 22:00 UTC
→ 2026-12-06 14:00 UTC. Local candle cache
`data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6,400 bars, HYPE
6,398). $10k/coin, taker fee 0.045%/side + 0.01% slippage/side,
funding off. Each underlying run WITH and WITHOUT the overlay
under its OWN `RiskConfig` — the only difference between a pair
is the entry veto. Runner:
`python3 strategies/cascade_standaside/run_backtest.py`.

Note: baselines differ from the original batch-49/52 reports
because the window is extended to 2026-12-06 (the originals ended
2026-11-28 / 2026-12-01).

## day_of_week_effect — with vs without overlay

| Coin | Variant | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD% |
|---|---|---|---|---|---|---|---|---|---|
| BTC | without | 75 | 40.0 | 1,310.88 | 2,182.00 | 871.12 | 1.35 | 1.16 | −13.4 |
| BTC | with | 64 | 40.6 | 1,722.73 | 2,473.50 | 750.77 | 1.55 | 1.53 | −11.5 |
| ETH | without | 75 | 52.0 | 3,351.17 | 4,070.61 | 719.44 | 2.00 | 2.58 | −8.0 |
| ETH | with | 65 | 55.4 | 3,271.45 | 3,893.94 | 622.49 | 2.26 | 2.65 | −7.0 |
| HYPE | without | 75 | 40.0 | 1,607.21 | 2,017.50 | 410.29 | 1.43 | 1.56 | −8.4 |
| HYPE | with | 70 | 41.4 | 1,870.98 | 2,260.99 | 390.00 | 1.56 | 1.82 | −7.4 |
| **Combined** | **without** | **225** | **44.0** | **6,269.26** | **8,270.11** | **2,000.85** | **1.58** | **2.06** | **−5.3** |
| **Combined** | **with** | **199** | **45.7** | **6,865.17** | **8,628.42** | **1,763.25** | **1.76** | **2.32** | **−4.6** |

Delta: **+$595.90** (trades 225 → 199). The overlay vetoed 26
entries; the vetoed trades were net losers on balance — BTC
+$411.85 and HYPE +$263.77 gained, ETH −$79.72 gave a little back.
PF 1.58 → 1.76, Sharpe 2.06 → 2.32, MaxDD −5.3% → −4.6%.

## hammer — with vs without overlay

| Coin | Variant | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD% |
|---|---|---|---|---|---|---|---|---|---|
| BTC | without | 37 | 37.8 | 181.15 | 594.66 | 413.51 | 1.08 | 0.28 | −6.6 |
| BTC | with | 36 | 36.1 | 139.58 | 542.77 | 403.18 | 1.07 | 0.23 | −7.0 |
| ETH | without | 41 | 43.9 | 2,602.89 | 3,056.61 | 453.72 | 2.14 | 2.06 | −6.0 |
| ETH | with | 39 | 43.6 | 2,182.42 | 2,607.23 | 424.81 | 1.99 | 1.85 | −5.5 |
| HYPE | without | 41 | 43.9 | 721.14 | 944.99 | 223.85 | 1.37 | 0.91 | −7.5 |
| HYPE | with | 40 | 42.5 | 705.12 | 924.11 | 218.99 | 1.36 | 0.91 | −7.6 |
| **Combined** | **without** | **119** | **42.0** | **3,505.18** | **4,596.26** | **1,091.08** | **1.55** | **1.84** | **−4.0** |
| **Combined** | **with** | **115** | **40.9** | **3,027.13** | **4,074.10** | **1,046.98** | **1.48** | **1.68** | **−3.7** |

Delta: **−$478.05** (trades 119 → 115). The overlay vetoed only
4 entries, but one of them — an ETH hammer long — was a winner
worth ~$420 gross; the vetoed trades were net winners on balance.
PF 1.55 → 1.48, Sharpe 1.84 → 1.68.

## Cascade counts (per coin, full window)

| Coin | Bars | Cascades | Up | Down | Stand-aside bars | % of bars |
|---|---|---|---|---|---|---|
| BTC | 6,400 | 61 | 34 | 27 | 347 | 5.4% |
| ETH | 6,400 | 73 | 36 | 37 | 408 | 6.4% |
| HYPE | 6,398 | 21 | 11 | 10 | 124 | 1.9% |
| **Total** | **19,198** | **155** | **81** | **74** | **879** | **4.6%** |

Cascades are rare: ~0.8% of bars on BTC/ETH, ~0.3% on HYPE.
The overlay idles entries on only ~5–6% of bars — it is a
surgical filter, not a regime switch.

## Post-cascade 6-bar continuation check

Fraction of cascade bars where the close 6 bars later is further
in the cascade direction than the cascade bar's own close:

| Coin | Continued | Scored | Rate |
|---|---|---|---|
| BTC | 23 | 61 | 37.7% |
| ETH | 31 | 73 | 42.5% |
| HYPE | 10 | 21 | 47.6% |
| **Combined** | **64** | **155** | **41.3%** |

The ledger review's claim was ~44%. Measured: **41.3%** —
consistent with the claim (below 50%, i.e. continuation is a
losing proposition on its own), and in the same ballpark. No
agreement was forced; this is the measured number on the batch-57
window. HYPE's 47.6% is within noise at n=21.

## Verdict

- **day_of_week_effect: HELPS** (+$595.90, PF 1.58 → 1.76,
  Sharpe 2.06 → 2.32, MaxDD improved). The calendar legs fire on
  fixed weekdays, so a cascade veto only ever removes a leg that
  happens to land in a post-cascade window — and those legs were
  losers on balance.
- **hammer: HURTS** (−$478.05, PF 1.55 → 1.48, Sharpe 1.84 →
  1.68). Hammer entries are themselves reversal signals printed
  after a sharp move; vetoing the 4 that followed a cascade
  removed a winning ETH long. The overlay and the pattern are
  fighting over the same bars.
- **Combined: HELPS, marginally** (+$117.86 across both
  strategies, 344 → 314 trades). By the pre-set rule (neutral if
  |Δ net| < $100 combined) this clears the bar for "helps" — but
  only just, and the split verdict means the honest read is
  **strategy-dependent, not a universal filter**: it helps the
  calendar strategy and hurts the reversal-pattern strategy. Do
  not ship the overlay as a blanket rule; if it is adopted at all,
  it belongs on day_of_week_effect only, and even there the
  +$596 on 26 vetoed trades is a small-sample result (one vetoed
  winner would erase most of it).

## Limitations

- The continuation check (n=155) and the vetoed-trade counts
  (26 and 4) are small samples; neither verdict is statistically
  strong.
- The cascade definition is a proxy for liquidations (range +
  volume + body on 1h bars), not actual liquidation data — a
  genuine liquidation feed could classify cascades more precisely.
- The overlay was tested only as an entry veto on these two
  strategies; its value as a "pull maker quotes" execution rule
  (the review's other half) is not measured here.
