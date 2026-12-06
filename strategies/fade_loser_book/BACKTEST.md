# fade_loser_book — Backtest

**Run:** 2026-12-06, `python3 -m strategies.fade_loser_book.run_backtest
--cache-dir /tmp/fade_loser_cache` from the repo root.
**Data:** live Hyperliquid `userFillsByTime` (time-paged, 15-day
chunks, ~0.5s between calls), 84,842 fills across 15 wallets;
local 1h candles `data/candles/{BTC,ETH,HYPE}_1h.csv`, 6,400 bars
each, 2026-03-14 22:00 → 2026-12-06 13:00 UTC.
**Screening window:** 2026-09-07 00:00 → 2026-12-06 14:00 UTC.
**Simulation window:** 2026-11-16 14:00 → 2026-12-06 14:00 UTC.
**Costs:** maker fee 0.015%/side on filled legs; 0.1% adverse
slippage cap on fill prices (see CALIBRATION.md).
**Sizing:** fixed $500 notional per faded trade (half size).

## Verdict: FAIL — no wallet passed the dual gate

No fade book was run: 0 eligible wallets, 0 faded trades, net $0.
The gate requires net-positive after fees over ≥100 faded trades;
with no eligible wallet there is nothing to score. This is a
screening result, not a book result — the fade thesis itself is
untested by this run.

## Screening table (90 days)

Markout = notional-weighted signed markout, **1h-bar-close proxy**
(price = close of the 1h bar containing the fill; the true 60s
markout is not computable over 90 days — see "Markout proxy
validation" below). Bottom-decile threshold: **−0.001228**.
Net PnL = Σ closedPnl − Σ fees over all fills in the window.
Median hold = median FIFO round-trip hold. All 15 wallets pass the
floors (≥50 fills, median hold ≥1h); the floors bind for nobody.

| wallet | fills | markout | n_scored | gate A | net PnL | gate B | median hold | eligible |
|---|---|---|---|---|---|---|---|---|
| Aaroh | 1,820 | +0.00033 | 106 | fail | +$37 | fail | 34.3h | no |
| GeorgV Copytrading | 1,307 | +0.00057 | 889 | fail | +$7,956 | fail | 5.0h | no |
| Queen [Bee] | 6,446 | +0.00040 | 784 | fail | +$1,707 | fail | 6.2h | no |
| Kairos Fi | 10,601 | −0.00117 | 2,770 | fail | +$5,458 | fail | 31.1h | no |
| AIQuantPulse | 29,437 | −0.00127 | 6,168 | **PASS** | +$30,737 | fail | 94.7h | no |
| V3 momentum | 3,076 | +0.00013 | 283 | fail | −$6,391 | **PASS** | 9.1h | no |
| songer1993.hl | 8,238 | +0.00002 | 4,811 | fail | +$4,438 | fail | 5.6h | no |
| winning-fortunes | 2,845 | +0.00156 | 131 | fail | −$54,160 | **PASS** | 72.5h | no |
| Apex Strategy | 1,795 | +0.00079 | 294 | fail | −$5,006 | **PASS** | 101.2h | no |
| pakhom | 11,165 | +0.00040 | 3,331 | fail | −$16,534 | **PASS** | 35.3h | no |
| Aquila Chrysaetos | 514 | +0.00138 | 68 | fail | +$17,308 | fail | 34.9h | no |
| Vapor Vault | 386 | −0.00064 | 56 | fail | +$5,876 | fail | 17.8h | no |
| Black Ops | 4,532 | +0.00164 | 4,532 | fail | −$349,657 | **PASS** | 60.0h | no |
| Ultron | 1,361 | +0.00138 | 1,361 | fail | −$246,284 | **PASS** | 66.0h | no |
| 69 Jump Street | 1,319 | −0.00295 | 308 | **PASS** | +$12,312 | fail | 38.2h | no |

## What the table says about the dual gate

The two gates are nearly disjoint in this universe, which is itself
evidence the dual gate is doing the job it was designed for:

* **Gate A passers (2):** 69 Jump Street (worst markout, −0.00295)
  and AIQuantPulse (−0.00127). Both are **net profitable**
  (+$12,312 and +$30,737). Bad entries, good exits — fading them
  would fade wallets whose exits more than compensate.
* **Gate B passers (6):** V3 momentum, winning-fortunes, Apex,
  pakhom, Black Ops, Ultron — all **markout-positive**. The two
  biggest losers are the most markout-positive wallets in the
  universe: Black Ops −$349,657 (gross −$334,680, fees $14,977)
  with markout +0.00164, and Ultron −$246,284 (gross −$235,685,
  fees $10,599) with markout +0.00138. Good entries, catastrophic
  exits/overtrading — the overtrader trap, exactly as theorised.
  Fading on PnL alone would fade good entries.
* **Near miss:** Kairos Fi at −0.00117 sits just above the −0.001228
  threshold — but it is net +$5,458, so it would fail gate B anyway.
* **Nobody is close to both:** the closest any wallet comes to the
  intersection is Kairos Fi on gate A (and it fails B by $5,458).
  The intersection is empty, not marginal.

## Markout proxy validation (true 60s vs 1h-bar-close proxy)

Window 2026-12-03 02:19 → 2026-12-06 14:00 UTC (the only window
where 1m candles exist: BTC/ETH/HYPE 5,023 / 5,021 / 5,023 1m bars).
True 60s markout from live 1m candles vs the proxy on the same
fills:

| wallet | true 60s | proxy | n |
|---|---|---|---|
| Aaroh | +0.00265 | +0.00023 | 26 |
| GeorgV Copytrading | +0.00152 | −0.00205 | 262 |
| Queen [Bee] | −0.00008 | +0.00018 | 173 |
| Kairos Fi | unscored | unscored | 0 |
| AIQuantPulse | −0.00030 | −0.00290 | 826 |
| V3 momentum | −0.00008 | −0.00001 | 23 |
| songer1993.hl | +0.00057 | +0.00149 | 508 |
| winning-fortunes | unscored | unscored | 2 |
| Apex Strategy | −0.00204 | +0.00203 | 46 |
| pakhom | −0.00088 | +0.01309 | 95 |
| Aquila Chrysaetos | unscored | unscored | 3 |
| Vapor Vault | unscored | unscored | 0 |
| Black Ops | +0.00039 | −0.00684 | 61 |
| Ultron | −0.00007 | +0.00215 | 42 |
| 69 Jump Street | −0.00020 | −0.00988 | 49 |

**Spearman ρ (true 60s vs proxy rank): −0.15 over 11 scored
wallets. Bottom-decile cutoff: true 60s −0.00088, proxy −0.00684.**

The proxy does NOT reproduce the 60s ranking — it disagrees in
both sign and magnitude (proxy values run to ±0.013 while true 60s
values stay within ±0.003; the proxy's 0–60-min horizon captures
far more variance than 60 seconds). Caveats: small samples for
several wallets, and a crash regime (BTC fell ~$52k → ~$46k over
Dec 4–6) dominates the window. Even so, the validation fails: gate
(a) as run is a **1h-horizon gate, not a 60s gate**, and the
no-eligible-wallet result is conditional on that proxy. The honest
next step is a true 60s markout from a 1m candle archive (or live
collection), not a wider proxy.

## Fade book

| | |
|---|---|
| Eligible wallets | none |
| Faded trades | 0 (gate needs ≥100) |
| Win rate / PF / expectancy | — |
| Gross / fees / net | $0.00 / $0.00 / $0.00 |
| Missed entries | — (no book) |
| Open lots at window end | 0 |

## Data completeness

* Time-paged fetch recovered the full window for every wallet:
  plain `userFills` would have capped at 2,000 fills (e.g.
  AIQuantPulse 29,437 fills; Queen [Bee] 6,446; pakhom 11,165;
  Kairos Fi 10,601). Cross-check vs plain `userFills`: **0 missing
  fills for all 15 wallets**; no duplicate tids; no chunk hit the
  2,000-fill cap without subdivision.
* Activity notes: Kairos Fi last fill 2026-10-24, Vapor Vault last
  fill 2026-10-21 (both inactive since — genuine, confirmed by the
  cross-check, not a fetch gap); pakhom first fill 2026-10-14.
  Wallets go quiet for days at a time (longest gaps 12–24 days),
  consistent with episodic vault activity.
* Markout coverage: all 15 wallets scored (min 56 scored fills,
  Vapor Vault); Black Ops and Ultron trade BTC/ETH/HYPE only
  (n_scored == n_fills).

## Caveats (do not skip)

1. **Proxy, not 60s.** Gate (a) used the 1h-bar-close proxy, which
   failed validation against true 60s markouts (ρ = −0.15). A
   60s-gate rerun could admit different wallets.
2. **In-sample screening.** The 90-day screening window overlaps
   the 20-day simulation window (Nov 16 → Dec 6). A cleaner design
   screens on Sep 7 → Nov 16 and trades Nov 16 → Dec 6; the overlap
   is moot here (no book ran) but must be fixed before any book
   result is trusted.
3. **Small universe.** 15 wallets; the bottom decile is ~1.5
   wallets by construction, so gate (a) is a 2-wallet pass set and
   the threshold is noisy. A wider wallet universe would stabilise
   it.
4. **Net PnL is realised-only.** Σ closedPnl − Σ fees excludes
   unrealised PnL on positions still open at Dec 6 14:00 UTC.
