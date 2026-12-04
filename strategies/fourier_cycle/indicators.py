"""Rolling FFT dominant-cycle indicators (John Ehlers cycle lineage).

On each bar, take the last 128 log closes, remove a least-squares
linear trend, and run a real FFT. The dominant cycle is the bin with
the largest power among periods 8-64 bars (FFT bins k=2..16 of a
128-point window); the cycle phase is the angle of that bin.

Columns:

    dom_period   -- dominant cycle period in bars (128 / k_dom),
                    NaN when the window has no power (flat series)
    spec_conc    -- spectral concentration = peak bin power / total
                    power over bins k=1..64 (DC excluded); 0 when
                    the window has no power
    cycle_phase  -- angle of the dominant FFT bin, radians in (-pi, pi]
    dphase       -- change in unwrapped cycle_phase from the prior
                    bar; 0.0 on the first valid bar
    ema_50       -- EMA(50) of close, the trend filter
    atr          -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i only.
The first valid row is bar 127 (the 128-bar window); EMA(50) is
NaN until bar 49.
"""

import numpy as np
import pandas as pd

from strategies import base as B

WINDOW = 128
MIN_PERIOD = 8
MAX_PERIOD = 64
EMA_SPAN = 50


def _fft_features(logc: np.ndarray):
    """Dominant period / concentration / phase for one detrended window."""
    n = len(logc)
    x = np.arange(n, dtype=float)
    # Least-squares linear detrend (Ehlers-style: remove trend so the
    # spectrum measures cycle, not drift).
    design = np.vstack([x, np.ones(n)]).T
    coef, *_ = np.linalg.lstsq(design, logc, rcond=None)
    y = logc - (coef[0] * x + coef[1])
    spec = np.fft.rfft(y)
    power = np.abs(spec) ** 2
    total = float(power[1:].sum())
    # A flat (or numerically flat) window leaves only ~1e-30 floating
    # residue; treat anything below 1e-18 as no power at all rather
    # than returning a meaningless dominant period.
    if total <= 1e-18:
        return np.nan, 0.0, 0.0
    k_min = int(np.ceil(WINDOW / MAX_PERIOD))  # 128/64 = 2
    k_max = int(np.floor(WINDOW / MIN_PERIOD))  # 128/8 = 16
    band = power[k_min : k_max + 1]
    k_dom = int(np.argmax(band)) + k_min
    peak = float(power[k_dom])
    return WINDOW / k_dom, peak / total, float(np.angle(spec[k_dom]))


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    logc = np.log(df["c"].to_numpy(dtype=float))
    period = np.full(n, np.nan)
    conc = np.zeros(n)
    phase = np.zeros(n)
    for i in range(WINDOW - 1, n):
        p, cnc, ph = _fft_features(logc[i - WINDOW + 1 : i + 1])
        period[i] = p
        conc[i] = cnc
        phase[i] = ph
    df["dom_period"] = period
    df["spec_conc"] = conc
    df["cycle_phase"] = phase
    # Unwrap the phase series (valid bars only — unwrapping across
    # the leading NaNs would poison the whole series) so dphase is
    # the per-bar advance of the cycle, not a +-2pi wrap artifact.
    dphase = np.zeros(n)
    if n > WINDOW:
        dphase[WINDOW:] = np.diff(np.unwrap(phase[WINDOW - 1 :]))
    df["dphase"] = dphase
    df["ema_50"] = B.ema(df["c"], EMA_SPAN)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
