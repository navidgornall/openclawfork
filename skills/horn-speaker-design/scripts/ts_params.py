"""Thiele-Small parameter parsing, validation, and horn-suitability analysis."""

from __future__ import annotations
import json
import math
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TSParams:
    """Standard Thiele-Small driver parameters."""
    fs: float           # Resonant frequency (Hz)
    qts: float          # Total Q factor (dimensionless)
    qes: float          # Electrical Q (dimensionless)
    qms: float          # Mechanical Q (dimensionless)
    vas: float          # Equivalent compliance volume (liters)
    sd: float           # Effective piston area (cm²)
    xmax: float         # Maximum linear excursion (mm)
    re: float           # DC resistance (Ω)
    spl: float          # Sensitivity (dB / 1W @ 1m)
    le: float = 0.5     # Voice coil inductance (mH)
    mms: float = 0.0    # Moving mass including air load (g), 0 = compute
    bl: float = 0.0     # Force factor (T·m), 0 = compute

    def __post_init__(self):
        if self.mms == 0.0 and self.fs > 0 and self.qes > 0 and self.re > 0:
            # Compute Mms from Re and Qes and Fs (approximate)
            # Bl = sqrt(Re * (2*pi*Fs)^2 * Mms / Qes)
            # Vas = rho * c^2 * Sd^2 / (Mms * (2*pi*Fs)^2)
            vas_m3 = self.vas * 1e-3
            sd_m2 = self.sd * 1e-4
            rho = 1.18  # kg/m³
            c = 343.0   # m/s
            omega_s = 2 * math.pi * self.fs
            self.mms = rho * c**2 * sd_m2**2 / (vas_m3 * omega_s**2) * 1000  # g
        if self.bl == 0.0 and self.mms > 0 and self.re > 0 and self.qes > 0:
            omega_s = 2 * math.pi * self.fs
            mms_kg = self.mms * 1e-3
            self.bl = math.sqrt(self.re * omega_s * mms_kg / self.qes)

    @property
    def sd_m2(self) -> float:
        return self.sd * 1e-4

    @property
    def vas_m3(self) -> float:
        return self.vas * 1e-3

    @property
    def sd_mm2(self) -> float:
        return self.sd * 100.0

    @property
    def cone_diameter_mm(self) -> float:
        """Effective cone diameter (mm) from Sd."""
        return 2 * math.sqrt(self.sd_m2 / math.pi) * 1000

    @property
    def cone_diameter_inch(self) -> float:
        return self.cone_diameter_mm / 25.4


@dataclass
class SuitabilityScore:
    topology: str
    score: float          # 0-10
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def analyze_suitability(p: TSParams) -> list[SuitabilityScore]:
    """Score driver suitability for front-loaded and back-loaded horn topologies."""
    scores: list[SuitabilityScore] = []

    # --- Back-loaded horn (BLH) ---
    blh = SuitabilityScore("back-loaded", 5.0)
    if p.qts >= 0.3:
        blh.score += 2.0
        blh.reasons.append(f"Qts={p.qts:.2f} ≥ 0.3 — good BLH match")
    else:
        blh.score -= 1.5
        blh.warnings.append(f"Qts={p.qts:.2f} < 0.3 — may need large back chamber; BLH less ideal")
    if p.qts <= 0.5:
        blh.score += 1.0
        blh.reasons.append("Qts in optimal 0.3–0.5 BLH range")
    elif p.qts > 0.7:
        blh.score -= 1.0
        blh.warnings.append("Qts > 0.7 — consider vented or simple BLH only")
    if p.fs <= 80:
        blh.score += 1.5
        blh.reasons.append(f"Low Fs={p.fs:.0f} Hz — deep bass potential in horn")
    elif p.fs > 120:
        blh.score -= 1.0
        blh.warnings.append(f"Fs={p.fs:.0f} Hz > 120 Hz — BLH bass extension will be limited")
    if p.spl >= 93:
        blh.score += 1.0
        blh.reasons.append(f"Good sensitivity {p.spl:.0f} dB")
    blh.score = max(0.0, min(10.0, blh.score))
    scores.append(blh)

    # --- Front-loaded horn (Klipsch Heritage style) ---
    flh = SuitabilityScore("front-loaded", 5.0)
    if p.spl >= 97:
        flh.score += 2.5
        flh.reasons.append(f"High sensitivity {p.spl:.0f} dB — ideal for horn loading")
    elif p.spl >= 94:
        flh.score += 1.0
        flh.reasons.append(f"Adequate sensitivity {p.spl:.0f} dB for front-loaded horn")
    else:
        flh.score -= 1.5
        flh.warnings.append(f"Low sensitivity {p.spl:.0f} dB — front-loaded horn benefits are reduced")
    if p.qts <= 0.35:
        flh.score += 2.0
        flh.reasons.append(f"Low Qts={p.qts:.2f} — excellent for front-loaded horn loading")
    elif p.qts <= 0.5:
        flh.score += 0.5
    else:
        flh.score -= 1.0
        flh.warnings.append(f"Qts={p.qts:.2f} > 0.5 — front-loaded horn will have rising bass response")
    if p.sd_m2 >= 0.05:
        flh.score += 1.5
        flh.reasons.append(f"Large Sd={p.sd:.0f} cm² — high displacement, good for bass horn")
    if p.fs <= 50:
        flh.score += 1.0
        flh.reasons.append(f"Very low Fs={p.fs:.0f} Hz — excellent bass horn extension")
    flh.score = max(0.0, min(10.0, flh.score))
    scores.append(flh)

    return sorted(scores, key=lambda s: s.score, reverse=True)


def load_params(source: dict | str) -> TSParams:
    """Load TSParams from a dict or a JSON file path."""
    if isinstance(source, str):
        with open(source) as f:
            data = json.load(f)
    else:
        data = source

    required = {"fs", "qts", "qes", "qms", "vas", "sd", "xmax", "re", "spl"}
    missing = required - set(data.keys())
    if missing:
        raise ValueError(f"Missing required TS parameters: {', '.join(sorted(missing))}")

    return TSParams(
        fs=float(data["fs"]),
        qts=float(data["qts"]),
        qes=float(data["qes"]),
        qms=float(data["qms"]),
        vas=float(data["vas"]),
        sd=float(data["sd"]),
        xmax=float(data["xmax"]),
        re=float(data["re"]),
        spl=float(data["spl"]),
        le=float(data.get("le", 0.5)),
        mms=float(data.get("mms", 0.0)),
        bl=float(data.get("bl", 0.0)),
    )
