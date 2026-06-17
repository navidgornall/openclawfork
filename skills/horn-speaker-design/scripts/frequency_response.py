"""
Simplified horn frequency response model.

Not a full BEM/FEM simulation, but useful for design guidance and
comparing options. Uses standard analytic approximations.
"""

from __future__ import annotations
import math
from dataclasses import dataclass

from horn_geometry import HornProfile, C
from ts_params import TSParams


@dataclass
class ResponsePoint:
    freq_hz: float
    spl_db: float


def horn_response(
    p: TSParams,
    horn: HornProfile,
    topology: str,          # 'front-loaded' or 'back-loaded'
    n_points: int = 100,
    f_min: float = 20.0,
    f_max: float = 20000.0,
) -> list[ResponsePoint]:
    """
    Compute approximate SPL response from f_min to f_max.

    Model components:
      1. Driver intrinsic response (mass-controlled rolloff above Fs, spring below Fs)
      2. Horn loading: +6 dB/octave from fc to ~3·fc, then flat radiation
      3. Below-fc rolloff: 12 dB/octave
      4. Voice coil inductance HF rolloff: 6 dB/octave above f_Le
    """
    fc = horn.cutoff_hz
    f_le = p.re / (2 * math.pi * (p.le * 1e-3)) if p.le > 0 else f_max * 2  # inductance rolloff
    fs = p.fs

    def log_range(lo, hi, n):
        return [lo * (hi / lo) ** (i / (n - 1)) for i in range(n)]

    freqs = log_range(f_min, f_max, n_points)
    points: list[ResponsePoint] = []

    # Normalise to 1 kHz baseline = driver sensitivity
    f_ref = 1000.0

    def driver_piston_response(f: float) -> float:
        """Velocity response of a simple piston (mass-spring-damper)."""
        omega = 2 * math.pi * f
        omega_s = 2 * math.pi * fs
        # Simplified second-order bandpass
        num = omega / omega_s
        denom = math.sqrt((1 - (omega / omega_s) ** 2) ** 2 + (omega / (omega_s * p.qts)) ** 2)
        if denom < 1e-12:
            denom = 1e-12
        return num / denom

    piston_ref = driver_piston_response(f_ref)
    if piston_ref < 1e-12:
        piston_ref = 1e-12

    for f in freqs:
        # 1. Driver piston velocity (linear scale)
        piston = driver_piston_response(f)
        spl = 20 * math.log10(max(piston / piston_ref, 1e-9))

        # 2. Horn loading boost
        if topology == "front-loaded":
            if f < fc:
                # 12 dB/oct rolloff below cutoff
                spl += 12 * math.log2(max(f / fc, 1e-6))
            elif f < 3 * fc:
                # Rising section as horn takes over
                spl += 3 * math.log2(f / fc)
            # Above 3*fc: flat (already normalised)
        else:  # back-loaded
            # Direct radiation path dominates at HF
            # Horn contribution at LF
            horn_spl = 0.0
            if f < fc:
                horn_spl = 12 * math.log2(max(f / fc, 1e-6))
            elif f < 2 * fc:
                horn_spl = 6 * math.log2(f / fc)
            spl += horn_spl * 0.5  # partial contribution

        # 3. Voice coil inductance HF rolloff
        if f > f_le:
            spl -= 6 * math.log2(f / f_le)

        spl += p.spl  # add driver sensitivity as reference

        points.append(ResponsePoint(freq_hz=f, spl_db=spl))

    return points


def sparkline(points: list[ResponsePoint], width: int = 60) -> str:
    """ASCII sparkline of the response."""
    spls = [pt.spl_db for pt in points]
    lo, hi = min(spls), max(spls)
    span = hi - lo if hi > lo else 1.0
    bars = "▁▂▃▄▅▆▇█"

    def bucket(v):
        idx = int((v - lo) / span * (len(bars) - 1))
        return bars[max(0, min(len(bars) - 1, idx))]

    step = max(1, len(points) // width)
    return "".join(bucket(spls[i]) for i in range(0, len(points), step))


def response_summary(points: list[ResponsePoint], ref_db: float | None = None) -> dict:
    """Key metrics from the response."""
    if ref_db is None:
        ref_db = max(pt.spl_db for pt in points if 300 <= pt.freq_hz <= 3000)
    minus3 = ref_db - 3
    f3_low = next((pt.freq_hz for pt in points if pt.spl_db >= minus3), points[0].freq_hz)
    f3_high = next((pt.freq_hz for pt in reversed(points) if pt.spl_db >= minus3), points[-1].freq_hz)
    return {
        "peak_spl_db": round(max(pt.spl_db for pt in points), 1),
        "f3_low_hz": round(f3_low, 1),
        "f3_high_hz": round(f3_high, 0),
        "bandwidth_hz": round(f3_high - f3_low, 0),
    }
