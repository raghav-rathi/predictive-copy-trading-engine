# Markout Scorer — Backtest (live run, Sun 2026-12-06)

**Run:** `python3 -m strategies.markout_scorer.run_markout`,
started ~09:57 EST, elapsed 249.9s (inside the 25-minute
timebox). Machine-readable output: `results.json` in this
directory. All numbers below are from that run; nothing here is
simulated or backfilled.

**Data:** live Hyperliquid `userFills` for the 15 public vault
wallets in `fetch.py` (verbatim from
`~/workspace/copy-trading/paper_targets.json`), filtered
client-side into W1 = 2026-11-16 14:00 → 2026-11-26 14:00 UTC
and W2 = 2026-11-26 14:00 → 2026-12-06 14:00 UTC.
**Fills in windows:** W1 3,713; W2 6,345. **Coins traded:** 58.
**Wallets that failed to fetch:** none. **Candle fetch
errors:** none (all three intervals).

## The finding that decides this experiment

Hyperliquid's public `candleSnapshot` serves only the most
recent ~5,000 candles per interval (probed 2026-12-06: a wide
1m request returned exactly 5,000 candles, 2026-12-03T02:41Z →
2026-12-06T14:00Z; 5m the same count from 2026-11-19; 15m the
full window, 1,921 candles). Consequences:

- **1m candles reach back only ~3.5 days.** W1 (Nov 16–26)
  has ZERO 60s-markout coverage for every wallet.
- **5m candles reach back ~17 days** (to ~Nov 19). W1 10min
  coverage is partial: Nov 19–26 only.
- **15m candles cover the full window.** Only the 15min
  horizon has complete coverage in both windows.

The `n` column below is the count of fills that actually had a
covering price — the markout is computed over those fills only,
never extrapolated.

## `userFills` 2,000-fill cap — which wallets are truncated

Three wallets hit the cap with their earliest returned fill
inside the window span, so their W1 counts are LOWER BOUNDS
(earlier fills are unknowable from this endpoint):

| Wallet | Earliest fill returned | W1 blind spot |
|---|---|---|
| AIQuantPulse | 2026-12-01T12:40Z | entire W1 unknown (0 fills seen) |
| songer1993.hl | 2026-11-19T09:47Z | Nov 16–19 unknown |
| pakhom | 2026-11-22T17:13Z | Nov 16–22 unknown |

Two wallets were inactive in both windows (0 fills in W1 and
W2): Kairos Fi (last fill before Nov 16) and Vapor Vault.
69 Jump Street and Aquila Chrysaetos had 0 fills in W1 only
(69 Jump Street: 173 in W2; Aquila: 19 in W2). No wallet
failed to fetch.

## W1 per-wallet table (2026-11-16 → 2026-11-26)

60s markouts: n/a for every wallet (no 1m candles reach W1).

| wallet | fills | 10m bp (n) | 15m bp (n) | net PnL $ | max DD $ |
|---|---|---|---|---|---|
| 69 Jump Street | 0 | n/a (0) | n/a (0) | 0.00 | 0.00 |
| AIQuantPulse | 0 | n/a (0) | n/a (0) | 0.00 | 0.00 |
| Aaroh | 99 | +0.14 (47) | −1.15 (99) | −4,054.49 | 4,054.49 |
| Apex Strategy | 167 | +2.05 (124) | +5.72 (167) | −369.39 | 1,191.78 |
| Aquila Chrysaetos | 0 | n/a (0) | n/a (0) | 0.00 | 0.00 |
| Black Ops | 118 | −2.29 (118) | −8.64 (118) | −93,257.37 | 93,257.37 |
| GeorgV Copytrading | 149 | +9.65 (141) | −12.82 (149) | −4,449.62 | 4,449.62 |
| Kairos Fi | 0 | n/a (0) | n/a (0) | 0.00 | 0.00 |
| Queen [Bee] | 746 | −2.26 (482) | +0.36 (746) | −3.28 | 88.43 |
| Ultron | 53 | +0.85 (53) | −5.75 (53) | −75,503.35 | 75,503.35 |
| V3 momentum | 338 | +3.91 (102) | −7.18 (338) | −1,707.17 | 2,249.03 |
| Vapor Vault | 0 | n/a (0) | n/a (0) | 0.00 | 0.00 |
| pakhom | 750 | −12.00 (750) | −11.44 (750) | −675.21 | 796.67 |
| songer1993.hl | 1,200 | +6.55 (1,149) | +5.22 (1,200) | +155.58 | 118.39 |
| winning-fortunes | 93 | +36.56 (22) | −11.09 (93) | −109.26 | 496.81 |

W1 combined net PnL: −$179,973.55, dominated by Black Ops
(−$93,257) and Ultron (−$75,503), whose max DD equals |net
PnL| — monotonically losing cumulative-PnL curves in W1.

## W2 per-wallet table (2026-11-26 → 2026-12-06)

60s markouts cover only Dec 3–6 fills (1m retention); the `n`
column shows how many of each wallet's fills that is. 10min and
15min cover the full W2 window.

| wallet | fills | 60s bp (n) | 10m bp (n) | 15m bp (n) | net PnL $ | max DD $ |
|---|---|---|---|---|---|---|
| 69 Jump Street | 173 | −2.97 (108) | −2.93 (173) | −1.87 (173) | +1,361.86 | 6,649.43 |
| AIQuantPulse | 2,000 | +4.74 (1,733) | +15.30 (2,000) | +5.41 (2,000) | +14,455.88 | 8,533.79 |
| Aaroh | 48 | +3.07 (41) | +4.83 (48) | −0.46 (48) | +642.34 | 64.74 |
| Apex Strategy | 222 | +1.77 (130) | +23.92 (222) | −14.78 (222) | −5,424.62 | 5,471.04 |
| Aquila Chrysaetos | 19 | −0.32 (19) | −8.45 (19) | −38.10 (19) | −38.71 | 38.71 |
| Black Ops | 105 | +4.90 (61) | −34.56 (105) | −28.97 (105) | −170,865.41 | 170,865.41 |
| GeorgV Copytrading | 351 | +8.19 (318) | +10.86 (351) | +23.00 (351) | +13,785.53 | 3,093.95 |
| Kairos Fi | 0 | n/a (0) | n/a (0) | n/a (0) | 0.00 | 0.00 |
| Queen [Bee] | 1,104 | −6.48 (602) | +12.60 (1,104) | +3.80 (1,104) | +319.19 | 130.48 |
| Ultron | 42 | −2.94 (42) | −37.12 (42) | −21.37 (42) | −115,370.00 | 115,370.00 |
| V3 momentum | 57 | +0.64 (51) | +31.97 (57) | −15.91 (57) | +1,349.78 | 6.19 |
| Vapor Vault | 0 | n/a (0) | n/a (0) | n/a (0) | 0.00 | 0.00 |
| pakhom | 1,249 | −1.59 (748) | −35.19 (1,249) | −28.12 (1,249) | −3,490.12 | 3,490.12 |
| songer1993.hl | 800 | −0.78 (670) | −2.39 (800) | −2.13 (800) | +688.10 | 220.69 |
| winning-fortunes | 175 | −68.86 (40) | −13.38 (175) | −19.27 (175) | −9,418.94 | 9,624.65 |

W2 combined net PnL: −$272,005.12, again dominated by Black
Ops (−$170,865) and Ultron (−$115,370). Positive-net wallets in
W2: AIQuantPulse +$14,456, GeorgV +$13,786, 69 Jump Street
+$1,362, V3 momentum +$1,350, songer1993.hl +$688, Aaroh
+$642, Queen [Bee] +$319 — but note GeorgV's W1 net PnL was
−$4,450 and its W1 15min markout −12.82bp vs W2 +23.00bp: the
same wallet flips sign between windows, which is what the
persistence test measures.

## Persistence results

Qualifying wallets (≥ 10 fills in EACH window, computable
markout at that horizon): the same 10 in every horizon —
Aaroh, Apex Strategy, Black Ops, GeorgV Copytrading,
Queen [Bee], Ultron, V3 momentum, pakhom, songer1993.hl,
winning-fortunes.

| Horizon | Price grid | W1 coverage | ρ | n | Verdict |
|---|---|---|---|---|---|
| 60s (GATE) | 1m candles | none | n/a | 0 | **INCONCLUSIVE** |
| 10min | 5m candles | Nov 19–26 only | 0.309 | 10 | PASS (marginal) |
| 15min | 15m candles | full | 0.261 | 10 | FAIL |

## Verdict

- **Gate (60s): INCONCLUSIVE.** Not a sample-size failure —
  the public 1m-candle endpoint cannot serve the W1 window at
  all. The exact Zhai replication (10s/60s markouts across
  adjacent 10-day windows) is not evaluable from public REST
  data as of this run; it would need a live-captured price feed
  (WebSocket trades) or a third-party candle archive.
- **10min: ρ = 0.309, marginal PASS** — but it clears the 0.3
  gate by 0.009 on partial W1 coverage, and the W1 top-ranked
  wallet (winning-fortunes +36.56bp on just n = 22 fills) flips
  to −13.38bp in W2. One small-n outlier doing that much work
  is not a robust pass.
- **15min: ρ = 0.261, FAIL** on full coverage in both windows.
  The two coarser horizons disagree, and neither approaches
  Zhai's ρ ≈ 0.52.
- **Net read:** no robust wallet-skill persistence in this
  15-vault sample. The copy thesis is NOT replicated. Do not
  advance to slow-copy on this evidence; the next step, if any,
  is a WebSocket-captured 10s-markout replication or a wider
  wallet set — not a copy book on ρ ≈ 0.26–0.31.
- **No 10s number is reported anywhere in this package.**
  Public REST 1m candles cannot resolve 10s markouts.
