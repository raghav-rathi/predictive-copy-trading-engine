# winner_drawdown_duration — backtest (batch 70)

Window t in [1773525600000, 1797688800000); bars BTC/ETH 6712,
HYPE 6710. Pooled haircut: 358 trades, net $10,113.48, gross
$12,718.08, fees $2,604.59, PF 1.56, expectancy $28.25, win
42.7%, Sharpe 2.60, maxDD -3.4% (MTM). Taker: net $9,495.76,
PF 1.52. (The Dec 18->19 extension closed one new hammer
trade, -$59.90 vs batch 69 — re-run of registry winners, NOT
new alpha.)

Daily realised curve on $60k, 281 zero-filled days
(2026-03-14..2026-12-19): 159 active days (69 winning, 90
losing), 122 zero days, final equity $70,113.48 (+16.86%).
Best day 2026-04-14 +$2,126.39; worst 2026-08-24 -$487.23;
longest losing-day streak 5d (2026-07-27..31).

Duration: max drawdown -$2,057.28 (-3.15% of the $65,248
peak), peak 2026-05-10, trough 2026-06-02 (23d down),
recovered 2026-06-30 (28d back, 51d peak-to-recovery).
Longest underwater stretch 50d (2026-05-11..06-29). But total
underwater time is 219/281 days = 77.9%, and the book ends
the window underwater. Ulcer index 1.096, pain index 0.762 —
depth-weighted pain is small. Taker: maxDD -3.24%, same
50d / 77.9% duration, Ulcer 1.132.

Verdict: **FAIL** — the longest-stretch leg passes (50 <=
60d), the frequency leg fails decisively (77.9% > 50%).
Honest read: drawdowns here are shallow and heal within ~7
weeks worst-case, but the equity curve is below its high-water
mark more than three days in four — new peaks are rare events
punctuating long recoveries, consistent with the concentrated
win head (batches 68-69). Anyone allocating to this book must
underwrite chronic underwater time, not depth. Zero-fill
caveat applies (122 idle days in the denominator).
