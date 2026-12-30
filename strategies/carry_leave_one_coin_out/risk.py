"""carry_leave_one_coin_out configs (batch 81). Always-on delta-neutral
funding carry, $10k/leg, 2%/yr spot drag, 9bp RT maker-haircut
(taker 11bp / maker-naive 3bp sensitivities). Paper only."""
START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798639200000    # exclusive; 2026-12-30 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
NOTIONAL_PER_LEG = 10_000.0
SPOT_DRAG_ANNUAL = 0.02
COST_BP = {"maker_haircut": 9.0, "taker": 11.0, "maker_naive": 3.0}
GATE_MIN_APR = 0.045  # ledger carry gate, applied to every 2-coin basket
