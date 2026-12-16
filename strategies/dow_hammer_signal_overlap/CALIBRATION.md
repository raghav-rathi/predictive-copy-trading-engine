# dow_hammer_signal_overlap — calibration (batch 67, pre-registered)

Question: are day_of_week_effect and hammer actually two different
signals, or do they fire on the same coin on the same bar often
enough that the pooled book is one bet counted twice? And when a
trade's entry coincides with the other strategy's entry signal, does
that coincidence help or hurt?

Method: signal frames (long_entry/short_entry per strategy/coin) and
pooled closed trades over window t in [1773525600000, 1797429600000)
(2026-03-14 22:00 UTC to 2026-12-16 14:00 UTC exclusive); haircut
9bp RT primary, taker 11bp sensitivity (signal overlap itself is
cost-model independent and reported once per book). An entry-signal
bar is a (coin, t) with long_entry or short_entry true (counted once
per strategy even if both sides fire). Overlap bars = (coin, t) in
both strategies' entry-signal sets; overlap % = overlap bars / total
entry-signal bars summed over both strategies. Also same-side
overlap ((coin,t,side) in both), opposite-side overlap, and Jaccard
|A∩B|/|A∪B| of the entry-signal bar sets, overall and per coin.
A pooled trade is "overlapped" if its entry_t coincides with the
other strategy's entry signal on the same coin (any side; same-side
flagged separately); report expectancy/net/PF of overlapped vs
non-overlapped trades. Note the harness executes the previous bar's
signal, so entry_t is the execution bar: the literal entry_t
coincidence is the gate input as specified, and a signal-bar-aligned
variant (other strategy signalling at entry_t - 1h, i.e. both signals
executing on the same bar) is reported alongside for interpretation,
not gated. Diagnostic only; paper only.

Gate (fixed before running, haircut): PASS only if overlap % < 10%
AND overlapped-trade expectancy >= $0 (second leg passes vacuously
if there are zero overlapped trades — stated explicitly if so).

Limitations: signal coincidence is not position overlap (holds can
overlap without coincident entries; batch 66 measured concurrency);
dow signals are calendar-scheduled (fixed weekday hours) so overlap
is partly mechanical; in-sample registry winners, selection bias
stands; overlapped-trade counts may be small, making expectancy
noisy; funding excluded (use_funding=False, batch 66 audit).
