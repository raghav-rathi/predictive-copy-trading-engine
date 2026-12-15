# winner_take_profit_overlay — calibration (batch 66, pre-registered)

Question: batch 64 (winner_mfe_mae) found 70.2% of losers were
once +50bp favourable (MFE) before closing red, and capture was
poor. Does a fixed take-profit overlay on the pooled dow+hammer
book rescue enough of those losers to outweigh truncating the
winners that run past the TP level?

Method: pooled closed trades rerun exactly as winner_drawdown_anatomy
(cascade_filter_v2 configs, maker-haircut 9bp RT primary, taker
11bp sensitivity, window t in [1773525600000, 1797343200000)).
For each closed trade and each TP threshold in {50, 75, 100,
150}bp: walk the coin's 1h bars from the entry bar; if favourable
excursion (bar high for longs, bar low for shorts, vs entry_px)
first reaches the TP level on a bar STRICTLY BEFORE the original
exit bar, the trade instead exits at the TP price. Recomputed
gross = TP_bp/1e4 x entry notional (entry_px x qty); fees kept
exactly as originally charged (approximation: exit-side fee would
scale with the TP exit price, a second-order difference, stated
not hidden); net = gross - original fees_usd. Trade count is
unchanged in every cell (overlay alters exits, never adds/removes
trades), so expectancy moves in lockstep with net.

Conservative intrabar rule: TP first touched on the original
exit bar itself counts as NOT filled — intrabar ordering vs the
original stop/signal exit is unobservable in 1h bars, so the
original exit stands. (The trade record carries no stop price,
so same-bar TP-vs-stop ambiguity on earlier bars cannot arise:
the original trade survived those bars, so its stop was not
touched there; only the exit bar is ambiguous.) Gap-through
opens beyond TP still fill at the TP price, not the open —
conservative. Entry-bar TP touches count (entry is at that
bar's open).

Caveats stated up front: overlay is applied to a fixed trade set
— in a live book an earlier TP exit frees the slot for new
entries and changes compounding/sizing of later trades; neither
effect is modelled. Threshold sweep is in-sample: picking the
best cell after seeing all four is selection, so the gate demands
a material margin, and even a PASS only earns a forward-paper
trial, not adoption.

Gate (fixed before running, haircut model): PASS only if the
best TP cell (by net) improves pooled net by >= 5% vs baseline
AND improves profit factor by >= 0.05 vs baseline AND alters
>= 50 trades. Expectancy improvement is implied by net at fixed
trade count and is reported, not gated separately. Diagnostic /
overlay study only; the counted print remains the baseline book.
