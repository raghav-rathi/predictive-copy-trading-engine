# Backtest — winner_subperiod (batch 62)

Diagnostic on the registry winners' trade set — NOT double-counted as
new alpha. Window t in [1773525600000, 1796997600000) (2026-03-14
22:00 UTC → 2026-12-11 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE,
$10k/coin per underlying, funding off, paper only. Subperiod tables
use the maker-haircut 9bp RT model (0.015% fee + 0.03% haircut per
side, `cascade_filter_v2/risk.py` configs); trades assigned by exit
time. Full numbers (incl. the daily rolling series) in
`results.json`; regenerate with
`python3 strategies/winner_subperiod/run_winner_subperiod.py`.

## Headline (full window)

| Model | Book | Trades | Win% | Net | Gross | Fees | PF | Sharpe | Max DD | Expectancy |
|---|---|---|---|---|---|---|---|---|---|---|
| haircut 9bp | day_of_week_effect | 231 | 44.6 | $7,252.36 | $8,918.79 | $1,666.43 | 1.67 | 2.31 | −5.1% | $31.40 |
| haircut 9bp | hammer | 120 | 41.7 | $3,601.24 | $4,500.14 | $898.90 | 1.56 | 1.87 | −3.9% | $30.01 |
| haircut 9bp | **combined** | **351** | **43.6** | **$10,853.60** | **$13,418.93** | **$2,565.33** | **1.63** | **2.83** | **−3.4%** | **$30.92** |
| taker 11bp | day_of_week_effect | 231 | 44.6 | $6,842.84 | $8,867.53 | $2,024.69 | 1.62 | 2.19 | −5.3% | $29.62 |
| taker 11bp | hammer | 120 | 41.7 | $3,393.96 | $4,489.05 | $1,095.08 | 1.52 | 1.77 | −4.0% | $28.28 |
| taker 11bp | combined | 351 | 43.6 | $10,236.80 | $13,356.58 | $3,119.78 | 1.59 | 2.68 | −3.5% | $29.16 |

## Split-half (boundary 2026-07-28 18:00 UTC) — the gate

| Book | Half | Trades | Win% | Net | PF | Expectancy | Share of net |
|---|---|---|---|---|---|---|---|
| day_of_week_effect | 1 | 114 | 45.6 | **+$3,977.19** | 1.83 | $34.89 | 54.8% |
| day_of_week_effect | 2 | 117 | 43.6 | **+$3,275.18** | 1.54 | $27.99 | 45.2% |
| hammer | 1 | 58 | 41.4 | **+$2,177.10** | 1.73 | $37.54 | 60.5% |
| hammer | 2 | 62 | 41.9 | **+$1,424.14** | 1.42 | $22.97 | 39.5% |
| combined | 1 | 172 | 44.2 | +$6,154.29 | 1.79 | $35.78 | 56.7% |
| combined | 2 | 179 | 43.0 | +$4,699.31 | 1.50 | $26.25 | 43.3% |

Both halves net-positive for each underlying → **gate PASS**. The
split is reasonably balanced (55/45 dow, 60/40 hammer), though both
legs earn less per trade in the second half.

## Thirds (boundaries 2026-06-13 11:20, 2026-09-12 00:40 UTC)

| Book | Third | Trades | Win% | Net | PF | Expectancy | Share of net |
|---|---|---|---|---|---|---|---|
| day_of_week_effect | 1 | 75 | 44.0 | +$2,264.94 | 1.71 | $30.20 | 31.2% |
| day_of_week_effect | 2 | 78 | 43.6 | +$1,211.80 | 1.30 | $15.54 | 16.7% |
| day_of_week_effect | 3 | 78 | 46.2 | +$3,775.62 | 2.07 | $48.41 | 52.1% |
| hammer | 1 | 37 | 40.5 | +$940.56 | 1.50 | $25.42 | 26.1% |
| hammer | 2 | 46 | 50.0 | +$3,406.57 | 2.50 | $74.06 | 94.6% |
| hammer | 3 | 37 | 32.4 | **−$745.90** | 0.67 | −$20.16 | −20.7% |
| combined | 1 | 112 | 42.9 | +$3,205.50 | 1.63 | $28.62 | 29.5% |
| combined | 2 | 124 | 46.0 | +$4,618.38 | 1.73 | $37.24 | 42.6% |
| combined | 3 | 115 | 41.7 | +$3,029.72 | 1.52 | $26.35 | 27.9% |

Concentration is real at this grain: dow's last third carries 52% of
its profit; hammer's middle third carries 95% of its profit and its
last third (Sep 12 → Dec 11) is net-negative. The combined book looks
even (30/43/28) only because the two legs' strong thirds differ.

## Monthly (UTC, by exit; Mar/Dec partial)

| Month | dow trades | dow net | dow PF | hammer trades | hammer net | hammer PF | combined net | combined PF |
|---|---|---|---|---|---|---|---|---|
| 2026-03* | 12 | +$1,352.65 | 8.77 | 5 | −$20.77 | 0.90 | +$1,331.87 | 4.48 |
| 2026-04 | 24 | +$2,021.50 | 4.37 | 16 | +$781.96 | 2.16 | +$2,803.46 | 3.20 |
| 2026-05 | 27 | −$890.16 | 0.48 | 14 | +$397.57 | 1.51 | −$492.59 | 0.80 |
| 2026-06 | 27 | +$1,750.12 | 3.30 | 10 | +$471.91 | 1.75 | +$2,222.03 | 2.60 |
| 2026-07 | 27 | −$480.66 | 0.73 | 15 | +$448.66 | 1.55 | −$32.00 | 0.99 |
| 2026-08 | 24 | −$539.47 | 0.67 | 13 | +$966.12 | 2.38 | +$426.65 | 1.18 |
| 2026-09 | 27 | −$21.40 | 0.99 | 19 | +$753.59 | 1.80 | +$732.19 | 1.31 |
| 2026-10 | 27 | +$1,472.03 | 2.46 | 11 | −$340.97 | 0.57 | +$1,131.06 | 1.63 |
| 2026-11 | 27 | +$532.90 | 1.33 | 13 | +$411.77 | 1.83 | +$944.67 | 1.45 |
| 2026-12* | 9 | +$2,054.87 | 15.72 | 4 | −$268.60 | 0.24 | +$1,786.27 | 4.62 |

\* Partial month (window starts Mar 14, ends Dec 11).

dow is green in 6/10 months but with violent swings: four straight
non-positive months May–Sep (except Jun), then a huge partial
December (+$2,055 on 9 trades, 28% of its total net — do not
annualise). Hammer is green 7/10 months, steadier mid-window
(Apr–Sep all green), red in Oct and partial Dec. Combined: 8/10
months green; best full month April (+$2,803, 26% of combined net).

## Rolling 60-day net (273 daily points)

| Book | Min | @ | Max | @ | Median | Frac. positive | Last (Dec 11) |
|---|---|---|---|---|---|---|---|
| day_of_week_effect | −$1,020.13 | 2026-08-29 | +$3,844.30 | 2026-05-08 | +$1,039.06 | 0.795 | +$3,224.48 |
| hammer | −$438.86 | 2026-11-11 | +$2,795.50 | 2026-09-12 | +$864.63 | 0.839 | **−$396.66** |
| combined | −$515.08 | 2026-06-14 | +$5,247.58 | 2026-05-10 | +$1,844.68 | 0.967 | +$2,827.82 |

The combined book's trailing-60d net was positive 96.7% of days.
But hammer ends the window underwater on a 60d lookback (−$397) —
its recent form is the weakest part of the book; dow ends near its
best (+$3,224) on the strength of partial December.

## Gate verdict: PASS (with concentration caveats)

Pre-registered gate (CALIBRATION.md): both halves net-positive for
each underlying. dow +$3,977/+$3,275, hammer +$2,177/+$1,424 →
**PASS**. Honest context: this is in-sample stability, not OOS proof;
hammer's profit is 95% middle-third and its last third + trailing
60d are negative; dow leans on its last third (52%) and a 9-trade
partial December. The carrying subperiods are dow T3 / hammer T2 —
different windows, which is why the combined thirds look balanced.
