# winner_sprt_forward — Calibration (batch 77)

## Question
Forward OOS (forward_paper_v18, OOS day 18) stands at cumulative
net -$1,180.22 over n=16 closed trades. Under a Sequential
Probability Ratio Test of H0: per-trade expectancy <= 0 against
H1: expectancy = in-sample pooled mean mu (normal approximation,
in-sample per-trade sd sigma), where does the forward
log-likelihood ratio sit relative to the alpha = beta = 0.05 Wald
boundaries, how many further trades at in-sample expectancy would
it take to cross the upper boundary, and what cumulative net at
n=20/30/50 would cross each boundary?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff LLR > B = -ln(19) ≈ -2.9444 — i.e. the forward evidence
is not yet decisive against the book at alpha = beta = 0.05.
FAIL means the SPRT has crossed (or reached) the lower boundary
and H0 (expectancy <= 0) is accepted over H1 (expectancy = mu).
Fails closed if <30 pooled in-sample trades. Threshold fixed
before any batch-77 run of this unit; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_forward_power (cascade_filter_v2 configs, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798293600000). mu and sigma are the pooled
in-sample per-trade net PnL mean and sd (ddof=1). Forward LLR
(normal approx, known sigma):
LLR = (mu/sigma^2) * (forward_cum - n_forward*mu/2), with
forward_cum = -$1,180.2206699729713 at n_forward = 16.
Boundaries A = ln((1-beta)/alpha) = ln(19), B = -ln(19).
Each further trade earning exactly mu adds mu^2/(2*sigma^2) to
the LLR; additional trades to cross A is the ceiling of
(A - LLR) / (mu^2/(2*sigma^2)) (0 if already crossed).
Cumulative net at horizon N crossing a boundary L solves
cum = N*mu/2 + L*sigma^2/mu. Taker sensitivity recomputes mu and
sigma from the taker book; the forward aggregate is unchanged.
Diagnostic only, same trades; the counted print is the
dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted as independent capital.

## Limitations
Normal approximation with plug-in mu/sigma from selected registry
winners — exactly the quantities forward evidence is
contradicting (selection caveat, Bonferroni p~0.75 from batch 62
stands). H1 = in-sample mean is generous: failing to cross B
does not show expectancy > 0, only that evidence against the
full in-sample mean is not yet decisive at 5%/5%. Per-trade PnL
is skewed with a negative median, so the normal LLR is an
approximation; trades are treated as iid with known sigma.

Result: PASS — LLR -1.1477 > B -2.9444 (decision "continue";
384 more trades at mu to cross A). See BACKTEST.md.
