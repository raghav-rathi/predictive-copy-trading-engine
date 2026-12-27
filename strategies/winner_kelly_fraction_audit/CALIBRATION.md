# winner_kelly_fraction_audit — Calibration (batch 78)

## Question
What stake fraction does the pooled dow+hammer book's own
trade distribution justify — binary Kelly f* = p - (1-p)/b
(p = win rate, b = avg win / |avg loss|) vs the empirical
growth-optimal fraction — and is f* in a sane range?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff binary f* in (0, 0.25] AND empirical growth at half
the growth-optimal f is > 0. Fails closed if <30 pooled trades.
Thresholds fixed before any batch-78 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_sprt_forward (cascade_filter_v2 configs, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window
t in [1773525600000, 1798380000000). Stake scaling, stated
explicitly: bankroll multiplier per trade =
1 + f * (net_pnl_i / 100), where $100 is a 1% risk unit on a
$10k book, so f=1 replays each trade's dollar PnL as a
percentage of the $100 unit. Empirical growth
g(f) = mean(log(1 + f * net_pnl_i / 100)), grid f in [0, 2]
step 0.01; f making any multiplier <= 0 is ruin (g undefined).
Growth-optimal f is the grid argmax; growth at half-optimal,
at f*, and at f*/2 all reported. Diagnostic only, same trades;
the counted print is the dow+hammer re-run extended 1 day, not
new alpha, and this diagnostic is not double-counted.

## Limitations
In-sample distribution of selected registry winners
(selection caveat, Bonferroni p~0.75 from batch 62 stands;
forward OOS cum -$1,180.22, n=16 contradicts it). Kelly assumes
iid trades with this exact distribution — winner trades are
autocorrelated and right-tail concentrated (median trade
loses), so any f here is an upper bound, not a sizing
recommendation. The $100-unit scaling makes absolute g values
scale-dependent; only comparisons across f are meaningful.
Binary f* compresses the whole distribution into p and b.

Result: PASS — f* 0.1379 in (0, 0.25], g(half-optimal) > 0.
See BACKTEST.md.
