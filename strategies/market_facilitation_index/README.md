# Bill Williams Market Facilitation Index

MFI = (High − Low) / Volume, from Bill Williams' "Trading
Chaos". Each bar is classified against the prior bar — Green
(MFI up, volume up), Fade (MFI down, volume down), Fake (MFI
up, volume down), Squat (MFI down, volume up). The squat bar is
the absorption bar: range narrows while volume rises, buyers
and sellers fighting to a standstill. The trade is the
resolution of the squat in the direction price breaks, with
volume participating.

## Rules

- **MFI:** (H − L) / V per bar; V = 0 → MFI = 0.
- **Classification vs prior bar:** Green = MFI↑ + V↑; Fade =
  MFI↓ + V↓; Fake = MFI↑ + V↓; Squat = MFI↓ + V↑. Bar 0 has no
  prior bar and is classified as none of the four.
- **Long entry:** the previous bar was a Squat AND the current
  bar closes above the squat bar's high with volume up vs the
  squat bar.
- **Short entry:** the previous bar was a Squat AND the current
  bar closes below the squat bar's low with volume up vs the
  squat bar.
- **Long exit:** a Fade bar prints OR the close falls below the
  squat bar's low (failed breakout).
- **Short exit:** a Fade bar prints OR the close rises above the
  squat bar's high (failed breakout).
- "The squat bar's high/low" for the exit is the most recent
  squat bar's high/low (forward-filled) — the signal layer is
  stateless, so it cannot know which squat triggered the open
  position; see CALIBRATION.md.
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 30 bars (MFI needs one prior bar; margin for the ATR).

All computation is causal: every value on bar i uses data
through bar i only.

## Sources

- Bill Williams Market Facilitation Index (LuxAlgo):
  https://www.luxalgo.com/library/concept/bill-williams-market-facilitation-index/
- Bill Williams, "Trading Chaos" (squat / absorption concept).

## Files

- `indicators.py` — MFI + four-way classification + squat levels
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_market_facilitation_index.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/market_facilitation_index -v
python3 strategies/market_facilitation_index/run_backtest.py
```

## Verdict

LOSER: −$8,030.55 combined on 1,176 trades (Sharpe −3.27,
MaxDD −28.5%, PF 0.73). On hourly crypto a squat is usually
just a quiet hour, not absorption before a move — the Fade
exit closes positions fast and fees ($7,717) are nearly the
whole loss. See BACKTEST.md for the honest numbers.

Paper only, no live execution.
