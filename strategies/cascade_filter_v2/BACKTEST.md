# Backtest — cascade_filter_v2

Window: `t in [1773525600000, 1796824800000)` = 2026-03-14 22:00 UTC
→ 2026-12-09 14:00 UTC. Local candle cache
`data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6,472 bars, HYPE
6,470). $10k/coin, funding off. Primary cost model: maker with
adverse-selection haircut, 9bp round trip (0.015% maker fee +
0.03% haircut per side); taker 11bp round trip as sensitivity.
Each underlying run under its OWN `RiskConfig` with only the fee
rates replaced — the only difference between variants is the entry
veto. Runner:
`python3 strategies/cascade_filter_v2/run_cascade_filter_v2.py`.

Note: baselines differ slightly from the batch-57 report because
the window is extended to 2026-12-09 (the batch-57 window ended
2026-12-06). No new cascade bars fired Dec 6–9 (155 cascades,
same as batch 57).

## Part (a) — adverse selection avoided (6-bar markouts, bp/trade)

Markout = signed 6-bar move from the harness fill price (next
bar's open). Negative = the entry would have lost over the next
6 bars.

### day_of_week_effect (231 signals)

| Coin | Signals | Post-cascade | Mean all | Mean post-cascade | Mean not post-cascade | Toxic (n) | Mean toxic | Aligned (n) | Mean aligned |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 77 | 12 | +13.4 | −9.0 | +17.5 | 4 | +28.1 | 8 | −27.5 |
| ETH | 77 | 11 | +29.4 | +25.3 | +30.1 | 5 | +42.1 | 5 | +9.5 |
| HYPE | 77 | 5 | +33.3 | −81.0 | +41.3 | 1 | −55.2 | 1 | +200.1 |
| **Combined** | **231** | **28** | **+25.4** | **−8.4** | **+30.0** | **10** | **+26.8** | **14** | **+2.0** |

### hammer (135 signals)

| Coin | Signals | Post-cascade | Mean all | Mean post-cascade | Mean not post-cascade | Toxic (n) | Mean toxic | Aligned (n) | Mean aligned |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 41 | 1 | +2.7 | −97.9 | +5.2 | 0 | — | 1 | −97.9 |
| ETH | 47 | 2 | +2.3 | +4.7 | +2.2 | 1 | +53.5 | 0 | — |
| HYPE | 47 | 1 | −23.5 | −0.2 | −24.0 | 0 | — | 0 | — |
| **Combined** | **135** | **4** | **−6.6** | **−22.2** | **−6.1** | **1** | **+53.5** | **1** | **−97.9** |

Read: post-cascade entries average **−8.4bp (dowe) / −22.2bp
(hammer)** over 6 bars vs **+30.0bp / −6.1bp** for entries taken
outside post-cascade windows — standing aside does avoid adverse
selection on average (~38bp/trade of markout on dowe). But the
directional split does NOT support the refinement's hypothesis:
**toxic entries (cascade against the entry) averaged +26.8bp
(dowe, n=10) and +53.5bp (hammer, n=1)** — positive, not toxic —
while aligned entries averaged +2.0bp / −97.9bp. On this window,
cascades against the entry were not the bad case. Both splits are
small samples (n=10/14 and n=1/1) and the HYPE aligned +200.1bp
is a single signal; do not over-read either direction.

## Part (b) — variant backtests, haircut model (9bp RT)

### day_of_week_effect

| Coin | Variant | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD% |
|---|---|---|---|---|---|---|---|---|---|
| BTC | none | 76 | 39.5 | 1,462.73 | 2,183.50 | 720.77 | 1.39 | 1.27 | −12.6 |
| BTC | blanket6 | 65 | 40.0 | 1,852.86 | 2,473.85 | 620.99 | 1.59 | 1.62 | −11.1 |
| BTC | dir3 | 72 | 38.9 | 1,433.92 | 2,115.80 | 681.88 | 1.41 | 1.27 | −13.1 |
| ETH | none | 76 | 52.6 | 3,535.59 | 4,131.11 | 595.52 | 2.07 | 2.68 | −7.5 |
| ETH | blanket6 | 66 | 56.1 | 3,436.87 | 3,952.26 | 515.38 | 2.34 | 2.75 | −6.6 |
| ETH | dir3 | 71 | 53.5 | 3,495.41 | 4,055.75 | 560.34 | 2.18 | 2.71 | −7.6 |
| HYPE | none | 76 | 39.5 | 1,567.52 | 1,906.98 | 339.46 | 1.41 | 1.51 | −8.3 |
| HYPE | blanket6 | 71 | 40.8 | 1,825.84 | 2,148.64 | 322.80 | 1.53 | 1.76 | −7.3 |
| HYPE | dir3 | 75 | 40.0 | 1,674.17 | 2,008.77 | 334.60 | 1.45 | 1.61 | −8.3 |
| **Combined** | **none** | **228** | **43.9** | **6,565.85** | **8,221.59** | **1,655.74** | **1.61** | **2.13** | **−5.1** |
| **Combined** | **blanket6** | **202** | **45.5** | **7,115.57** | **8,574.74** | **1,459.17** | **1.78** | **2.38** | **−4.5** |
| **Combined** | **dir3** | **218** | **44.0** | **6,603.51** | **8,180.32** | **1,576.81** | **1.65** | **2.18** | **−4.9** |

Delta vs none: blanket6 **+$549.72** (trades 228 → 202);
dir3 **+$37.66** (trades 228 → 218). The blanket rule is still
the best filter for dow; the refined rule gives back $512.06 of
the blanket's gain by re-admitting 16 trades that lost on balance.

### hammer

| Coin | Variant | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD% |
|---|---|---|---|---|---|---|---|---|---|
| BTC | none | 37 | 37.8 | 254.66 | 594.18 | 339.51 | 1.12 | 0.37 | −6.4 |
| BTC | blanket6 | 36 | 36.1 | 211.09 | 542.09 | 331.00 | 1.10 | 0.32 | −6.8 |
| BTC | dir3 | 37 | 37.8 | 254.66 | 594.18 | 339.51 | 1.12 | 0.37 | −6.4 |
| ETH | none | 41 | 43.9 | 2,695.32 | 3,067.92 | 372.61 | 2.20 | 2.12 | −5.9 |
| ETH | blanket6 | 39 | 43.6 | 2,266.93 | 2,615.71 | 348.78 | 2.05 | 1.91 | −5.3 |
| ETH | dir3 | 40 | 45.0 | 2,766.03 | 3,128.22 | 362.19 | 2.26 | 2.18 | −5.3 |
| HYPE | none | 42 | 42.9 | 651.25 | 838.04 | 186.78 | 1.32 | 0.83 | −7.3 |
| HYPE | blanket6 | 41 | 41.5 | 634.50 | 817.29 | 182.78 | 1.31 | 0.82 | −7.4 |
| HYPE | dir3 | 42 | 42.9 | 651.25 | 838.04 | 186.78 | 1.32 | 0.83 | −7.3 |
| **Combined** | **none** | **120** | **41.7** | **3,601.24** | **4,500.14** | **898.90** | **1.56** | **1.88** | **−3.9** |
| **Combined** | **blanket6** | **116** | **40.5** | **3,112.53** | **3,975.09** | **862.57** | **1.49** | **1.72** | **−3.6** |
| **Combined** | **dir3** | **119** | **42.0** | **3,671.95** | **4,560.44** | **888.49** | **1.58** | **1.91** | **−3.9** |

Delta vs none: blanket6 **−$488.71** (trades 120 → 116);
dir3 **+$70.72** (trades 120 → 119). The refined rule fixes
hammer: it vetoes only the 1 genuinely toxic entry (an ETH
short after an up-cascade) and keeps the ETH long the blanket
rule had wrongly vetoed in batch 57.

### Combined (dowe + hammer), haircut model

| Variant | Trades | Net $ | Gross $ | Fees $ | PF |
|---|---|---|---|---|---|
| none | 348 | 10,167.09 | 12,721.73 | 2,554.64 | 1.59 |
| blanket6 | 318 | 10,228.10 | 12,549.83 | 2,321.74 | 1.66 |
| **dir3** | **337** | **10,275.46** | **12,740.76** | **2,465.30** | **1.62** |

## Taker sensitivity (11bp RT, combined)

| Variant | dowe net $ | hammer net $ | Combined net $ |
|---|---|---|---|
| none | 6,166.41 | 3,393.96 | 9,560.37 |
| blanket6 | 6,758.64 | 2,916.08 | 9,674.72 |
| dir3 | 6,221.00 | 3,467.41 | 9,688.41 |

Same ordering as the haircut model: dir3 > blanket6 > none
combined, blanket6 best on dow, dir3 best on hammer. The
conclusion does not depend on the cost model.

## Cascade counts (full window, unchanged from batch 57)

| Coin | Bars | Cascades | Up | Down | Stand-aside bars | % of bars |
|---|---|---|---|---|---|---|
| BTC | 6,472 | 61 | 34 | 27 | 347 | 5.4% |
| ETH | 6,472 | 73 | 36 | 37 | 408 | 6.3% |
| HYPE | 6,470 | 21 | 11 | 10 | 124 | 1.9% |
| **Total** | **19,414** | **155** | **81** | **74** | **879** | **4.5%** |

Post-cascade 6-bar continuation: 64/155 = **41.3%** (same as
batch 57 — no new cascades in the Dec 6–9 extension).

## Verdict — PASS on the gate, FAIL on the mechanism story

- **Gate: PASS.** Combined haircut net: dir3 $10,275.46 beats
  blanket6 $10,228.10 (+$47.36) and none $10,167.09 (+$108.37).
  The pre-set rule is satisfied.
- **But the margin is noise.** $47 on $10,275 of net across 337
  trades is 0.5% — one trade's worth. The per-strategy verdicts
  split in opposite directions (dow: blanket6 best by $512;
  hammer: dir3 best by $559), exactly the strategy-dependence
  batch 57 found, with the sign flipped per strategy. There is
  no evidence here for a *general* directional filter.
- **The markout evidence contradicts the directional hypothesis.**
  Entries after a cascade *against* the trade averaged +26.8bp
  (dowe) — the "toxic" case was profitable on average. What the
  markouts DO support is standing aside after cascades in
  general (post-cascade −8.4bp vs +30.0bp not-post-cascade on
  dowe). The blanket rule's edge on dow comes from vetoing
  post-cascade entries broadly, not from the direction split.
- **Recommendation:** do not ship dir3 as a general filter. Keep
  the blanket 6-bar rule on `day_of_week_effect` (its +$550
  under the haircut model replicates batch 57's +$596), use dir3
  on `hammer` only (it repairs the batch-57 harm: −$489 →
  +$71), and treat both as small-sample results (26 and 4 vetoed
  trades in batch 57; 10 toxic signals here). The "pull maker
  quotes after cascades" half of the review's proposal remains
  untested — it needs a maker-fill simulation, which is what
  `maker_pullback` (same batch) starts to build.

## Limitations

- Vetoed-trade counts are small (dowe 26 blanket / 10 dir3;
  hammer 4 blanket / 1 dir3); neither per-strategy delta is
  statistically strong.
- The markout toxic/aligned split is n=10/14 (dowe) and n=1/1
  (hammer) — the directional conclusion rests on almost no data.
- The cascade definition is a proxy for liquidations (range +
  volume + body on 1h bars), not actual liquidation data.
- The backtest entries still execute at next-bar open (taker-style
  fills) with the haircut booked as a fee — the "filter for maker
  quoting" half is modelled, not simulated.
