# winner_fee_share — Calibration (batch 69)

## Question
The ledger's central finding is that fees killed the 1h TA
program. For the surviving dow+hammer book, how large is the
fee burden relative to what the trades actually earn — and how
much could fees rise before net hits zero?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) total fees <= 20% of gross wins (sum of
positive gross PnL); (2) fee multiple to erase net
(gross PnL / fees) >= 3.0x. Fails closed if gross <= 0.

## Method
From pooled closed trades: total gross, fees, net; fees as
share of gross and of gross wins; net retention (net/gross);
fee per trade; fee multiple gross/fees; per-underlying split.
Taker (11bp) sensitivity reported, gate on haircut only.

## Limitations
Fees here are modelled (9bp haircut RT), not realised fills;
the multiple assumes gross is invariant to the fee regime,
which maker-vs-taker fill selection violates.

Result: PASS — fees are 8.9% of gross wins (gate <=20%), fee multiple to erase net 4.91x (gate >=3x), net retention 79.6% of gross. Unlike the dead 1h TA program, this book's gross edge is ~5x its fee bill at haircut costs.
