# winner_exit_reason — backtest (batch 65)

Haircut: signal 59tr +$10,583.57 PF 32.11 exp $179.38 (100.3%
of net); stop 295tr -$27.80 PF 1.00 exp -$0.09. Taker: signal
+$10,457.37 (105.2%), stop -$520.27 PF 0.97.

Consistent with batch 63 (hard stop subtracts in-sample):
trailing/stop exits churn at breakeven while signal-flip exits
harvest. A reason slice is not a strategy — removing stops
changes entries and sizing paths — so no 'drop the stop' claim.
