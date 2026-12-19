# carry_negative_funding_episodes — backtest (batch 70)

Basket (equal-weight, 6,712h, APR 7.33%): negative in 9.3%
of hours (621h), 258 episodes, duration median 1h / p90 4h /
max 29h. Deepest basket hour -0.33 bp/hr (-28.5% APR);
mean negative hour -4.43% APR. Cumulative net drag -0.41pp
of APR (-$94 on $30k over the window). Worst 7-day rolling
APR **-5.21%**.

Per coin ($10k each): BTC APR 6.15%, negative 18.0% of hours,
315 episodes (median 2h, p90 9h, max 45h), min -0.44 bp/hr,
drag -1.12pp (-$86), worst 7d -6.88%. ETH 6.14%, 17.5%,
315 episodes (2h/8h/64h), min -0.77 bp/hr, drag -1.33pp
(-$102), worst 7d -12.32%. HYPE 9.70%, 9.9%, 356 episodes
(1h/4h/13h), min -0.97 bp/hr, drag -1.00pp (-$77), worst 7d
+0.52% (never a negative week). Gross per-leg bleed sums to
-$265; the -$94 basket figure nets coins hour by hour.

Verdict: **FAIL** on the worst-week leg. Day to day the bleed
is trivial — short, shallow, single-digit share of hours —
but it clusters: the basket's worst week annualises to
-5.21% and ETH's to -12.32%, so a carry holder needs the
liquidity/margin to sit through negative weeks rather than
being forced out. HYPE is the defensive leg (richest APR,
no negative week); ETH is where bleed concentrates.
