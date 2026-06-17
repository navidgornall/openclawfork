"""
Back-loaded horn (BLH) cabinet designer.

The driver fires into a back chamber; its rear wave feeds an exponential horn.
The front wave radiates directly. At frequencies below horn cutoff, direct
radiation dominates; above it the horn takes over — giving extended bass.

Classic examples: Voigt pipe, Lowther enclosures, Fostex BK-200 series.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field

from horn_geometry import HornProfile, exponential_horn, recommended_cutoff, driver_based_max_width, effective_cutoff
from ts_params import TSParams
from front_loaded import Panel


@dataclass
class BLHDesign:
    driver: TSParams
    horn: HornProfile
    material_mm: float
    cabinet_width_mm: float
    cabinet_height_mm: float
    cabinet_depth_mm: float
    back_chamber_volume_l: float
    k_factor: float                  # Vb / Vas ratio used
    panels: list[Panel] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def design_back_loaded(
    p: TSParams,
    material_mm: float = 19.0,
    target_cutoff_hz: float | None = None,
    k_factor: float | None = None,
) -> BLHDesign:
    """
    Design a BLH enclosure.

    k_factor (Vb / Vas):
      - 0.3–0.4: tighter, more accurate bass
      - 0.5–0.6: more extended bass, slightly looser
    Auto-selects based on Qts if not provided.
    """
    MAX_HEIGHT_MM = 1900.0
    fc_base = target_cutoff_hz or recommended_cutoff(p.fs, p.qts, "back-loaded")

    # Auto k_factor: higher Qts drivers need larger back chamber
    if k_factor is None:
        if p.qts < 0.3:
            k_factor = 0.3
        elif p.qts < 0.45:
            k_factor = 0.4
        else:
            k_factor = 0.5

    vb_l = p.vas * k_factor
    vb_m3 = vb_l * 1e-3

    # Cap mouth area to a practical cabinet size
    max_w_mm = driver_based_max_width(p.sd_m2)
    sm_cap = max((max_w_mm / 1000) ** 2, p.sd_m2 * 4)

    # Iteratively increase fc if the horn won't fit in MAX_HEIGHT_MM
    fc = fc_base
    for _attempt in range(6):
        horn = exponential_horn(throat_area_m2=p.sd_m2, cutoff_hz=fc, mouth_multiplier=1.0)
        horn.mouth_area_m2 = min(horn.mouth_area_m2, sm_cap)
        horn.path_length_m = math.log(horn.mouth_area_m2 / horn.throat_area_m2) / horn.flare_const

        # Quick estimate of required total height
        m = horn.flare_const
        st = horn.throat_area_m2
        L = horn.path_length_m
        v_horn_est = st * (math.exp(m * L) - 1) / m if m > 1e-9 else st * L
        t_est = material_mm
        driver_d_est = p.cone_diameter_mm + 80
        interior_est = max(driver_d_est * 1.2, 200.0) - 2 * t_est
        back_ch_h_est = max(vb_m3 / ((driver_d_est / 1000) * (interior_est / 1000)) * 1000, 80.0)
        rough_h = v_horn_est / ((driver_d_est / 1000) * (interior_est / 1000)) * 1000 + back_ch_h_est + t_est * 4 + 60
        if rough_h <= MAX_HEIGHT_MM * 1.1 or target_cutoff_hz:
            break
        fc *= 1.4  # raise cutoff by ~½ octave and retry

    t = material_mm

    # Determine panel layout for a floor-standing tower BLH.
    # Width fixed to comfortably house the driver + some margin.
    driver_d_mm = p.cone_diameter_mm + 80  # flange clearance
    cabinet_width_mm = max(driver_d_mm, 220.0)
    interior_w = cabinet_width_mm - 2 * t

    # Overhead: back chamber + dividers + top/bottom panels
    overhead_mm = chamber_height_mm_est = max(
        vb_m3 / ((interior_w / 1000) * (driver_d_mm / 1000)) * 1000, 80.0
    )
    overhead_mm += t * 4 + 60

    # Total horn volume (integral of exponential S(x) dx from 0 to L)
    m = horn.flare_const
    st = horn.throat_area_m2
    L = horn.path_length_m
    if m > 1e-9:
        v_horn_m3 = st * (math.exp(m * L) - 1) / m
    else:
        v_horn_m3 = st * L

    # Required cross-section area to keep total height ≤ MAX_HEIGHT_MM
    available_h_m = (MAX_HEIGHT_MM - overhead_mm) / 1000
    available_h_m = max(available_h_m, 0.3)  # minimum 300mm horn height
    req_area_m2 = v_horn_m3 / available_h_m

    # Derive cabinet depth from required cross-section
    req_depth_m = req_area_m2 / (interior_w / 1000)
    cabinet_depth_mm = min(max(req_depth_m * 1000 + 2 * t, driver_d_mm * 1.2, 200.0), 700.0)
    interior_depth = cabinet_depth_mm - 2 * t

    # Back chamber: sized to Vb
    chamber_height_mm = max(vb_m3 / ((interior_w / 1000) * (interior_depth / 1000)) * 1000, 80.0)

    N_FOLDS = 3
    fold_heights_mm: list[float] = []
    section_area_m2 = (interior_w / 1000) * (interior_depth / 1000)
    segment_length = L / N_FOLDS

    for i in range(N_FOLDS):
        x_start = i * segment_length
        x_end = (i + 1) * segment_length
        if m > 1e-9:
            vol_seg = st * (math.exp(m * x_end) - math.exp(m * x_start)) / m
        else:
            vol_seg = st * segment_length
        h = vol_seg / section_area_m2 * 1000
        fold_heights_mm.append(max(h, 60.0))

    horn_total_h = sum(fold_heights_mm) + (N_FOLDS - 1) * t
    cabinet_height_mm = horn_total_h + chamber_height_mm + t * 4 + 60

    # ── Panels ──────────────────────────────────────────────────────────────
    panels: list[Panel] = []

    panels.append(Panel("Side Panel", cabinet_depth_mm, cabinet_height_mm, 2,
                         "Left and right outer walls"))
    panels.append(Panel("Top Panel", cabinet_width_mm, cabinet_depth_mm, 1,
                         "Top of cabinet (driver fires down into back chamber)"))
    panels.append(Panel("Driver Baffle", cabinet_width_mm - 2 * t, cabinet_depth_mm - 2 * t, 1,
                         f"Internal horizontal baffle; cut driver hole ⌀{p.cone_diameter_mm:.0f} mm "
                         f"({p.cone_diameter_inch:.1f}\")"))
    panels.append(Panel("Back Chamber Floor", cabinet_width_mm - 2 * t, cabinet_depth_mm - 2 * t, 1,
                         f"Floor of back chamber (volume {vb_l:.1f} L)"))
    panels.append(Panel("Bottom Panel / Horn Mouth", cabinet_width_mm, cabinet_depth_mm, 1,
                         "Horn mouth exits through or around this panel"))
    panels.append(Panel("Front Panel", cabinet_width_mm, cabinet_height_mm, 1,
                         "Front face (no cutouts needed — driver is internal)"))
    panels.append(Panel("Back Panel", cabinet_width_mm, cabinet_height_mm, 1, "Rear outer wall"))

    for i in range(N_FOLDS - 1):
        panels.append(Panel(
            f"Fold Divider {i + 1}",
            interior_w,
            interior_depth,
            1,
            f"Horizontal divider for fold {i + 1}↔{i + 2}",
        ))

    for i in range(N_FOLDS):
        side = "back" if i % 2 == 0 else "front"
        splitter_h = fold_heights_mm[i]
        splitter_d = interior_depth * 0.7
        panels.append(Panel(
            f"Channel Guide {i + 1}",
            splitter_d,
            splitter_h,
            1,
            f"Vertical guide attached to {side} wall — creates U-turn for fold {i + 1}",
        ))

    notes = [
        f"Horn cutoff frequency: {fc:.0f} Hz",
        f"Back chamber volume: {vb_l:.1f} L  (k = {k_factor:.2f} × Vas = {p.vas:.1f} L)",
        f"Horn path length: {horn.path_length_mm:.0f} mm ({horn.path_length_mm / 25.4:.1f}\")",
        f"Throat area (= Sd): {horn.throat_area_m2 * 1e4:.1f} cm²",
        f"Mouth area: {horn.mouth_area_m2 * 1e4:.0f} cm²",
        f"Driver cone diameter: {p.cone_diameter_mm:.0f} mm ({p.cone_diameter_inch:.1f}\")",
        f"All dimensions assume {material_mm:.0f} mm material.",
        "Recommended: 18 mm Baltic birch plywood.",
        "Back chamber must be airtight — seal all joins with silicone.",
        "Port the horn mouth toward the floor for best bass coupling.",
    ]

    return BLHDesign(
        driver=p,
        horn=horn,
        material_mm=material_mm,
        cabinet_width_mm=cabinet_width_mm,
        cabinet_height_mm=cabinet_height_mm,
        cabinet_depth_mm=cabinet_depth_mm,
        back_chamber_volume_l=vb_l,
        k_factor=k_factor,
        panels=panels,
        notes=notes,
    )
