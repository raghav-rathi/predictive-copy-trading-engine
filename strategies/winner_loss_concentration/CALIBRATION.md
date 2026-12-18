# winner_loss_concentration — Calibration (batch 69)

## Question
Batch 68 showed the win side is head-concentrated (top-10 = 63%
of net). Is the loss side symmetric — a few disasters carrying
gross losses — or diffuse churn? Symmetric concentration would
argue for a disaster filter; diffuse losses argue stops already
cap the tail.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) worst-10 trades contribute <= 40% of gross
losses (sum of |net| over losing trades); (2) at least 15
worst-first trades are needed to reach 50% of gross losses.
Fails closed if there are no losing trades.

## Method
Sort pooled closed trades worst-first; cumulative share of gross
losses at worst 1/5/10/20/35/50; trades-to-half/full gross
losses; Gini/HHI over loss magnitudes; net after deleting the
worst 5/10/20 (ex-post, diagnostic only). Taker sensitivity
reported, gate on haircut only.

## Limitations
Ex-post sort: deleting worst trades is not a filter. Gross-loss
shares ignore that some large losses pair with large wins in the
same regime.

Result: PASS decisively — losses are diffuse churn, not disasters: worst-10 = 7.6% of gross losses (gate <=40%), 74 trades to half (gate >=15), worst trade -$141.86. Asymmetry vs batch 68 is the finding: win head concentrated, loss side capped by stops.
