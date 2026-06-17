"""Horn profile geometry: exponential and tractrix."""

from __future__ import annotations
import math
from dataclasses import dataclass

C = 343.0  # speed of sound in air, m/s


@dataclass
class HornProfile:
    """Computed horn geometry parameters."""
    topology: str           # 'exponential' or 'tractrix'
    cutoff_hz: float        # horn cutoff frequency (Hz)
    throat_area_m2: float   # throat area (m²)
    mouth_area_m2: float    # minimum mouth area (m²)
    path_length_m: float    # horn acoustic path length (m)
    flare_const: float      # exponential flare constant m (1/m)
    # Sampled cross-sections along the path (x, area_m2)
    profile_points: list[tuple[float, float]]

    @property
    def throat_radius_m(self) -> float:
        return math.sqrt(self.throat_area_m2 / math.pi)

    @property
    def mouth_radius_m(self) -> float:
        return math.sqrt(self.mouth_area_m2 / math.pi)

    @property
    def throat_diameter_mm(self) -> float:
        return self.throat_radius_m * 2000

    @property
    def throat_diameter_inch(self) -> float:
        return self.throat_diameter_mm / 25.4

    @property
    def mouth_diameter_mm(self) -> float:
        return self.mouth_radius_m * 2000

    @property
    def path_length_mm(self) -> float:
        return self.path_length_m * 1000

    def area_at(self, x_m: float) -> float:
        """Cross-sectional area at position x along the horn (exponential)."""
        return self.throat_area_m2 * math.exp(self.flare_const * x_m)


def exponential_horn(
    throat_area_m2: float,
    cutoff_hz: float,
    n_points: int = 100,
    mouth_multiplier: float = 1.0,
) -> HornProfile:
    """
    Compute an exponential horn profile.

    The minimum mouth area for effective radiation at cutoff:
        Sm = c² / (4π · fc²)

    mouth_multiplier > 1 extends the mouth (lower ripple, better bass).
    """
    m = 2 * math.pi * cutoff_hz / C  # flare constant (1/m)
    # Minimum mouth area for radiation resistance ~ 0.5 at cutoff
    sm_min = C**2 / (4 * math.pi * cutoff_hz**2)
    mouth_area = sm_min * mouth_multiplier
    # Ensure mouth ≥ throat
    mouth_area = max(mouth_area, throat_area_m2 * 4)

    L = math.log(mouth_area / throat_area_m2) / m  # horn path length (m)

    xs = [i * L / (n_points - 1) for i in range(n_points)]
    points = [(x, throat_area_m2 * math.exp(m * x)) for x in xs]

    return HornProfile(
        topology="exponential",
        cutoff_hz=cutoff_hz,
        throat_area_m2=throat_area_m2,
        mouth_area_m2=mouth_area,
        path_length_m=L,
        flare_const=m,
        profile_points=points,
    )


def tractrix_horn(
    throat_area_m2: float,
    cutoff_hz: float,
    n_points: int = 100,
) -> HornProfile:
    """
    Compute a tractrix horn profile.
    The tractrix curve gives the mathematically ideal expansion for a
    piston source; better HF dispersion than exponential.

    The throat radius r0 = sqrt(St / π).
    The tractrix is parameterised by angle θ ∈ (0, π):
        x(θ) = r0 · [cos θ + ln(tan(θ/2))]  (accumulated depth)
        r(θ) = r0 · sin θ                    (local radius)
    We map θ from π/2 → θ_min to grow the mouth.
    """
    r0 = math.sqrt(throat_area_m2 / math.pi)

    # Choose θ_min so mouth area equals the exponential horn's minimum mouth
    sm_min = C**2 / (4 * math.pi * cutoff_hz**2)
    mouth_area = max(sm_min, throat_area_m2 * 4)
    r_mouth = math.sqrt(mouth_area / math.pi)
    # r(θ) = r0 · sin θ  → θ_min = arcsin(r_mouth / r0) if r_mouth < r0, else use
    # the full tractrix which grows from r0 at θ=π/2.
    # For a standard tractrix the radius GROWS as θ decreases from π/2.
    # r(θ=π/2) = r0 (throat), r → ∞ as θ → 0 (mouth side).
    # We stop when r reaches r_mouth.
    if r_mouth <= r0:
        r_mouth = r0 * 4  # safety fallback
    theta_min = math.asin(min(r0 / r_mouth, 1.0))
    theta_max = math.pi / 2

    thetas = [theta_max - (theta_max - theta_min) * i / (n_points - 1) for i in range(n_points)]

    def tractrix_x(theta: float) -> float:
        # x = r0*(cos(theta) + ln(tan(theta/2))) relative to throat
        return r0 * (math.cos(theta) + math.log(math.tan(theta / 2)))

    x0 = tractrix_x(theta_max)
    raw_points: list[tuple[float, float]] = []
    for theta in thetas:
        x = tractrix_x(theta) - x0
        r = r0 * math.sin(theta)
        area = math.pi * r**2
        raw_points.append((abs(x), area))

    # Sort by x ascending
    raw_points.sort(key=lambda p: p[0])
    path_length = raw_points[-1][0]

    # Flare constant: approximate equivalent exponential m
    m_equiv = math.log(raw_points[-1][1] / raw_points[0][1]) / max(path_length, 1e-6)

    return HornProfile(
        topology="tractrix",
        cutoff_hz=cutoff_hz,
        throat_area_m2=throat_area_m2,
        mouth_area_m2=mouth_area,
        path_length_m=path_length,
        flare_const=m_equiv,
        profile_points=raw_points,
    )


def driver_based_max_width(sd_m2: float) -> float:
    """
    Suggest a practical max cabinet width in mm based on driver size.
    Scales with driver area so large woofers get larger cabinets.
    """
    return min(900.0, max(350.0, (sd_m2 ** 0.5) * 3000))


def effective_cutoff(mouth_area_m2: float) -> float:
    """Back-compute the actual -3dB cutoff for a given mouth area."""
    return C / (2 * (math.pi * mouth_area_m2) ** 0.5)


def recommended_cutoff(fs: float, qts: float, topology: str) -> float:
    """
    Recommend a horn cutoff frequency based on driver TS params.
    BLH: fc ≈ 0.85 * Fs keeps the driver near resonance for smooth response.
    Front-loaded: fc chosen for desired low-frequency extension (often 50-80 Hz).
    """
    if topology == "back-loaded":
        # For high-Qts drivers the BLH can't control the driver much below Fs
        if qts >= 0.45:
            return fs * 1.0      # cut off at Fs, accept limited bass extension
        elif qts >= 0.35:
            return fs * 0.90
        else:
            return fs * 0.80     # well-controlled drivers extend slightly below Fs
    else:
        # Front-loaded: target Fs * 1.5 is practical, min 50 Hz
        return max(50.0, fs * 1.5)
