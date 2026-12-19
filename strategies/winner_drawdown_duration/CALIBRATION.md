# winner_drawdown_duration — Calibration (batch 70)

## Question
Depth is known (maxDD ~-3.4% MTM). What about TIME: how long
does the pooled book sit below its high-water mark, how often,
and how long does the worst episode take to heal? A shallow
drawdown that lasts most of the year is a different risk than
the depth number suggests.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) longest underwater stretch <= 60 days;
(2) <= 50% of days underwater. Fails closed if no trades.

## Method
Daily realised-PnL equity curve on $60k book capital (6 books
x $10k): each closed trade's net_pnl lands on its UTC exit
date; every calendar day in the window is present, zero-filled
when nothing exits (2026-03-14..2026-12-19, 281 days).
Underwater = end-of-day equity below the running peak
(starting capital is the initial peak). Report max DD depth,
peak/trough/recovery dates and day counts, longest underwater
stretch, % days underwater, longest losing-day streak, Ulcer
index (RMS of % drawdown) and pain index (mean % drawdown).
Taker sensitivity reported, gate on haircut only.

## Limitations
Zero-fill/idle-day flattery: 122 of 281 days have no exits.
Idle days at the peak dilute % underwater (flattering); idle
days below the peak extend underwater stretches with no new
losses (penalising) — either way the denominator is calendar
time, not trading time. Realised exit-day PnL only: intra-
trade mark-to-market drawdown is invisible here (the pooled
MTM maxDD is -3.4%, deeper than this curve's -3.15%), and
exit clustering makes single days lumpy (best day +$2,126 =
21% of total net).

Result: FAIL — longest underwater 50d passes, but 77.9% of
days underwater fails the <=50% leg by a wide margin; taker
identical on duration (50d, 77.9%).
