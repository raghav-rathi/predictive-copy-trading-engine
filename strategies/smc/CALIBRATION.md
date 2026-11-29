# Smart Money Concepts (SMC) — Calibration

Diagnostic only. The shipped config was fixed from the source
before any backtest was run; nothing below changes it, and no
parameter was tuned to PnL.

## Spec corrections found during implementation

1. **Pivot confirmation lag (lookahead).** A 5-bar pivot at bar k
   needs bars k+1 and k+2 to close before it exists as a fact. A
   naive centered-pivot computation would let the state machine
   test bar k's close against a level that is only knowable at
   k+2. Fixed by shifting confirmed pivots by 2 bars: at bar i
   only pivots at index <= i-2 are visible. The truncation test
   (`test_no_lookahead_truncation`) confirms indicator and signal
   values at bar j are identical on the full frame and on the
   frame truncated at j.
2. **BOS/CHoCH as crosses, not levels.** The brief states BOS as
   "close above last swing high while in uptrend". Read literally
   as a level condition, every bar closing beyond the level is a
   new BOS, spawning a fresh order block and resetting the 20-bar
   retest window on each bar the market spends beyond the level.
   Implemented as a cross instead (close beyond the level while
   the prior close was not), matching the house `crossed_above` /
   `crossed_below` primitive and the ordinary meaning of "break".
   A break that is re-tested and re-broken still fires again, as
   a genuine second cross.
3. **First break sets structure silently.** With no prevailing
   trend there is nothing for a BOS to continue or a CHoCH to
   break against, so the first close beyond a swing level sets
   `struct` (+1/-1) with no event, no order block, and no entry.
   This costs exactly one event per series. Tested explicitly
   (`test_first_break_sets_structure_silently`).
4. **Order-block search bound.** "Last opposing candle before the
   break" is searched strictly before the break bar (the break
   bar itself cannot be the opposing candle: its close is beyond
   the swing level, on the far side of the block), back at most
   100 bars. An event with no opposing candle in that window
   carries no zone and clears any pending event. In the batch-50
   window every BOS/CHoCH event found an opposing candle (624 /
   604 / 646 OB events on BTC / ETH / HYPE, equal to the event
   counts), so the bound never bit.
5. **Pending-event replacement.** A newer BOS/CHoCH replaces any
   unconsumed pending event (fresh 20-bar window, its own block).
   The old block is stale once structure has broken again.
6. **Not implemented: OB invalidation.** The source notes that
   once price closes back *through* an order block it is
   generally considered invalidated. The brief's spec does not
   include invalidation, and adding it would be a judgment call
   on top of the specified mechanism, so it is not implemented.
   It is a candidate refinement, not a shipped behavior.

## Diagnostic: BOS-only vs CHoCH-only entry legs

Same Hyperliquid 1h data as BACKTEST.md (BTC/ETH/HYPE, pinned
batch-50 window 2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC;
same costs/sizing, 2xATR stop, 3xATR trail, 48-bar max hold).
The variants re-run `add_signals(df, ...)` — everything else
stays fixed. Exits are the CHoCH flags in every variant.

| Variant | Coin | Trades | Win% | Net $ | Sharpe | PF | Expectancy |
|---|---|---|---|---|---|---|---|
| BOS + CHoCH (shipped) | BTC | 147 | 27.9% | -$993 | -0.77 | 0.86 | -$6.75 |
| BOS + CHoCH (shipped) | ETH | 132 | 29.5% | -$215 | -0.12 | 0.96 | -$1.63 |
| BOS + CHoCH (shipped) | HYPE | 147 | 27.2% | -$1,543 | -1.39 | 0.75 | -$10.50 |
| BOS + CHoCH (shipped) | **Combined** | **426** | **28.2%** | **-$2,751** | **-1.29** | **0.85** | **-$6.46** |
| BOS-only | BTC | 98 | 30.6% | -$524 | -0.46 | 0.88 | -$5.35 |
| BOS-only | ETH | 95 | 27.4% | -$1,267 | -1.23 | 0.69 | -$13.34 |
| BOS-only | HYPE | 114 | 26.3% | -$1,903 | -1.89 | 0.66 | -$16.69 |
| BOS-only | **Combined** | **307** | **28.0%** | **-$3,694** | — | — | **-$12.03** |
| CHoCH-only | BTC | 81 | 22.2% | -$1,396 | -1.67 | 0.64 | -$17.23 |
| CHoCH-only | ETH | 78 | 32.1% | +$724 | 0.84 | 1.22 | +$9.28 |
| CHoCH-only | HYPE | 82 | 34.1% | -$205 | -0.25 | 0.93 | -$2.50 |
| CHoCH-only | **Combined** | **241** | **29.5%** | **-$877** | — | — | **-$3.64** |

(Variant trade counts do not add to the shipped count: the
harness holds one position at a time, so removing a leg changes
which later signals get taken and how the equity — hence 1%-risk
sizing — evolves.)

## Event counts (shipped config, batch-50 window)

| Coin | BOS bull | BOS bear | CHoCH bull | CHoCH bear | Long entries | Short entries |
|---|---|---|---|---|---|---|
| BTC | 157 | 171 | 148 | 148 | 73 | 85 |
| ETH | 147 | 150 | 153 | 154 | 71 | 77 |
| HYPE | 173 | 192 | 141 | 140 | 73 | 100 |

Roughly 600 structure breaks per coin produce only ~150-170
retest entries: most breaks never see price close back inside
their block within 20 bars, and the one-position-at-a-time
harness skips the rest. The retest itself is the scarce step,
not the break.

## One-line verdict

- **Shipped (BOS + CHoCH):** combined -$2,751 on 426 trades —
  a loser on every coin.
- **BOS-only:** combined -$3,694 on 307 trades — worse than
  shipped on every coin. Trend-continuation retests are the
  weaker leg here.
- **CHoCH-only:** combined -$877 on 241 trades — the least bad
  split (ETH +$724, PF 1.22 is its only green cell), but still
  negative combined and negative on BTC (-$1,396) and HYPE.
  One green coin-leg in a diagnostic split is not an edge.
- **Shipped decision:** keep BOS + CHoCH as the registry config
  regardless. The variants are diagnostic only; none of them
  clears the bar, and shipping CHoCH-only on the strength of
  "least bad" would be tuning to this window's noise.

## Audit

- **Lookahead audit:** no lookahead found. Pivots are
  confirmation-lagged by 2 bars; BOS/CHoCH are closes tested
  against confirmed levels; the OB search looks strictly
  backwards; the retest uses the bar's own close; ATR(14) is
  Wilder smoothing. The truncation test confirms it.
- **Source check:** the mechanism matches the cited MQL5 post —
  BOS as trend-continuation break, CHoCH as against-trend break,
  OB as the last opposing candle before the break, retest entries
  at the block. Caveat: the post is a vendor blog promoting the
  author's paid MT5 SMC indicator, so it is a methodology
  write-up with a sales tail, not independent research; the
  backtest above is the evidence, and it is negative. FVGs,
  liquidity pools, and strong/weak levels from the post are not
  implemented (not in the brief).
- **Tests:** 15/15 pass (`python3 -m unittest
  strategies.smc.test_smc`).
- **No parameter was tuned to PnL.** Pivot length (5 bars),
  retest window (20), OB lookback (100), and risk are fixed from
  the brief.
