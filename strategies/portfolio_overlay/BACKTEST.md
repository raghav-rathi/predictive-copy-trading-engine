# Backtest — portfolio_overlay (batch 61)

Window: `t in [1773525600000, 1796911200000)` = 2026-03-14 22:00 UTC
→ 2026-12-10 14:00 UTC exclusive. Local candle cache
`data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6,496 bars, HYPE
6,494). 6 books: day_of_week_effect + hammer × BTC/ETH/HYPE,
$10k/book ($60k total), each under its own RiskConfig, cost model
maker-haircut **9bp RT** (1.5bp fee + 3.0bp haircut per side),
funding off. Runner:
`python3 strategies/portfolio_overlay/run_portfolio_overlay.py`.

Daily basis: per-book daily equity = last hourly MTM equity of
each UTC day; 270 common return days, 2026-03-16 → 2026-12-10
(HYPE's cache starts 2026-03-15, so the first common return day
is Mar 16; the dropped Mar 15 was warmup/flat). Overlays scale
daily book returns — per-trade sizing does not re-scale
(approximation documented in `CALIBRATION.md`).

## Counted baseline (trade frames — batch 61's book)

| Book | Trades | Wins | Win% | Net $ | Gross $ | Fees $ | PF |
|---|---|---|---|---|---|---|---|
| day_of_week_effect | 228 | 100 | 43.9 | 6,565.85 | 8,221.59 | 1,655.74 | 1.61 |
| hammer | 120 | 50 | 41.7 | 3,601.24 | 4,500.14 | 898.90 | 1.56 |
| **Combined baseline** | **348** | **150** | **43.1** | **10,167.09** | **12,721.73** | **2,554.64** | **1.59** |

`results.json: baseline = {trades 348, wins 150, win_rate 0.4310,
net 10167.09, gross 12721.73, fees 2554.64, PF 1.5901}` — gross
and fees from the trade frames, for coordinator aggregation.
Per-book: dow BTC +$1,462.73 / ETH +$3,535.59 / HYPE +$1,567.52;
hammer BTC +$254.66 / ETH +$2,695.32 / HYPE +$651.25.

The Dec 9→10 window extension closed no new trades, so this
reproduces batch 60's "none" combined book exactly.

## Variants (daily-compounded on $60k, gate basis)

| Variant | Net $ | Sharpe (daily) | MaxDD% | Worst week | Gate |
|---|---|---|---|---|---|
| (a) Baseline equal-weight | **10,537.79** | **2.62** | **−3.12** | −1.56% (ending 2026-05-17) | — |
| (b) Inverse-vol | 9,489.20 | 2.38 | −3.39 | −1.66% (ending 2026-05-17) | FAIL |
| (c) DD throttle 10%/5% | 10,537.79 | 2.62 | −3.12 | −1.56% (ending 2026-05-17) | FAIL |

Baseline daily net ($10,537.79) vs trade-frame net ($10,167.09):
the +$370.70 gap is +$352.64 MTM on the dow Thursday shorts
still open at window end (BTC +$182.44, ETH +$124.64, HYPE
+$45.56; hammer flat) plus +$18.06 of daily mean-return
compounding drift vs the summed equity curve ($70,519.73).
Gate comparisons use the daily basis for all variants.

**Correlation:** dow vs hammer daily portfolio returns
**+0.123** over 270 days — genuinely diversifying, which is why
combined drawdown (−3.12% daily) is shallower than either leg.

**Inverse-vol detail:** average book weights BTC 0.217, ETH
0.167, HYPE 0.116 (vs 0.167 equal) for both strategies. Net
retention 90.0% (passes the >=80% leg) but maxDD *worsens* by
8.9% relative (−3.39% vs −3.12%), failing the >=20% improvement
leg by a wide margin. Mechanism: vol-weighting underweights
HYPE and overweights BTC, while the profit is concentrated in
the ETH books and hammer/BTC is the weakest leg (+5.3bp/trade
expectancy, see cost_breakeven) — the overlay tilts capital
toward low-vol, low-edge books. Equal weight was already the
better risk allocation *on this window*.

**Throttle detail:** 0 of 270 days throttled. The trigger
(prior-day DD > 10%) is ~3x deeper than anything the combined
book experienced (−3.12% max). The variant is therefore
identical to baseline: it neither helps nor hurts, and this
window cannot falsify it. It remains untested insurance, not a
validated overlay.

## Verdict — FAIL: hold both, weight equally, skip the overlays

- **Gate: FAIL.** Inverse-vol: maxDD improvement −8.9% (bar
  +20%), net retention 90.0%. Throttle: improvement 0.0%,
  retention 100%. Neither passes; unit verdict FAIL as
  pre-registered.
- The diversification benefit is already in the baseline:
  +0.12 correlation compresses combined maxDD below either leg.
  No overlay tested improves on equal weight.
- Do not re-tune the throttle trigger down to ~3% to make it
  "work" on this window — that would be fitting the insurance
  to the observed drawdown, exactly what CALIBRATION.md forbids.
  If forward paper ever prints a >10% combined DD, the throttle
  question reopens with real data.

## Limitations

- In-sample window, selected winners: baseline net/Sharpe are
  upward-biased (see cost_breakeven caveat). The overlay
  *comparison* shares the same books/days and is less exposed,
  but inverse-vol's failure partly reflects where in-sample
  profit happened to sit (ETH), which may not persist.
- Daily-return scaling approximation: overlays do not re-size
  trades or alter intra-day paths; a live implementation would
  differ in detail.
- 270 daily observations, one regime path; worst-week and maxDD
  are single-path statistics with wide uncertainty.
- Funding off, matching winner grading.
