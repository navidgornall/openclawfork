"""
Front-loaded horn cabinet designer (Klipsch Heritage style).

Calculates a folded exponential bass horn and returns all panel dimensions.
The fold layout targets a practical cabinet proportions:
  - Width ≈ 24-30 inches
  - Depth ≈ 18-24 inches
  - Height ≈ 24-36 inches
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field

from horn_geometry import HornProfile, exponential_horn, recommended_cutoff, driver_based_max_width, effective_cutoff
from ts_params import TSParams


@dataclass
class Panel:
    name: str
    width_mm: float
    height_mm: float
    quantity: int = 1
    notes: str = ""

    @property
    def width_inch(self) -> float:
        return self.width_mm / 25.4

    @property
    def height_inch(self) -> float:
        return self.height_mm / 25.4


@dataclass
class FrontLoadedDesign:
    driver: TSParams
    horn: HornProfile
    material_mm: float          # panel material thickness
    cabinet_width_mm: float
    cabinet_height_mm: float
    cabinet_depth_mm: float
    back_chamber_volume_l: float
    fold_widths_mm: list[float]  # width of each fold section
    fold_heights_mm: list[float] # height of each fold section
    panels: list[Panel] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def design_front_loaded(
    p: TSParams,
    material_mm: float = 19.0,
    target_cutoff_hz: float | None = None,
    cabinet_width_mm: float | None = None,
) -> FrontLoadedDesign:
    """
    Design a Klipsch Heritage-style folded bass horn for the given driver.

    Strategy:
    - Compute exponential horn profile from Sd to minimum mouth area.
    - Fold the path into a cabinet using 180° U-turns.
    - Derive panel list for the woodworker.
    - Back chamber (from driver's rear) sized at 10-20% Vas to control LF.
    """
    # Max cabinet width for practical woodworking (driver-scaled or user override)
    MAX_WIDTH_MM = cabinet_width_mm or driver_based_max_width(p.sd_m2)

    # Clamp mouth area to what fits in the cabinet (square mouth assumption)
    sm_practical = (MAX_WIDTH_MM / 1000) ** 2
    sm_practical = max(sm_practical, p.sd_m2 * 4)  # mouth must be at least 4× throat

    # Compute fc either from user override or from what the practical mouth achieves
    if target_cutoff_hz:
        fc = target_cutoff_hz
    else:
        fc_ideal = recommended_cutoff(p.fs, p.qts, "front-loaded")
        # Actual achievable fc given the mouth we can fit
        fc_from_mouth = effective_cutoff(sm_practical)
        # Use the higher (worse) of the two — limited by whichever constraint binds
        fc = max(fc_ideal, fc_from_mouth)

    horn = exponential_horn(
        throat_area_m2=p.sd_m2,
        cutoff_hz=fc,
        mouth_multiplier=1.0,
    )
    # Override mouth area to the practical size (avoids huge cabinets)
    horn.mouth_area_m2 = sm_practical

    # Cabinet width: mouth fills the bottom of the cabinet
    mouth_w = math.sqrt(sm_practical) * 1000  # mm, square-equivalent
    if cabinet_width_mm is None:
        cabinet_width_mm = max(mouth_w * 1.05, 400.0)

    t = material_mm  # panel thickness shorthand

    # Available interior width for the folded horn sections
    interior_width = cabinet_width_mm - 2 * t

    # Fold the horn path into vertical sections of this interior width.
    # Each fold section is interior_width deep × some height.
    # Section area = interior_width × section_height
    # We step along the horn profile, accumulating area changes.

    # Discretise the horn into folds.
    # Fold 1: throat side, narrow. Fold N: mouth side, wide.
    N_FOLDS = 4  # 4-fold design (like La Scala bass bin)

    # For each fold, determine the average cross-section area.
    # Divide path length into N equal segments.
    segment_length = horn.path_length_m / N_FOLDS

    fold_heights_mm: list[float] = []
    fold_widths_mm: list[float] = []

    for i in range(N_FOLDS):
        x_mid = (i + 0.5) * segment_length
        area_m2 = horn.area_at(x_mid)
        # Section is interior_width wide; height = area / interior_width
        interior_w_m = interior_width / 1000
        section_height_m = area_m2 / interior_w_m
        fold_heights_mm.append(section_height_m * 1000)
        fold_widths_mm.append(interior_width)

    # Total cabinet height = sum of fold heights + N_FOLDS dividers + top + bottom
    total_internal_height = sum(fold_heights_mm)
    cabinet_height_mm = total_internal_height + (N_FOLDS + 1) * t

    # Cabinet depth = interior width + 2 * side panels (already accounted in width)
    # Add driver baffle area and back panel
    # Depth: leave room for driver magnet + back chamber
    # Back chamber: target 15% Vas
    back_chamber_vol_l = p.vas * 0.15
    back_chamber_depth_m = back_chamber_vol_l * 1e-3 / (p.sd_m2 * 1.5)
    back_chamber_depth_mm = max(back_chamber_depth_m * 1000, 80.0)
    cabinet_depth_mm = back_chamber_depth_mm + t * 2 + 40  # 40mm baffle margin

    # Build the panel list
    panels: list[Panel] = []

    # Outer shell
    panels.append(Panel("Side Panel", cabinet_depth_mm, cabinet_height_mm, 2,
                         "Left and right outer sides"))
    panels.append(Panel("Top Panel", cabinet_width_mm, cabinet_depth_mm, 1,
                         "Top of cabinet"))
    panels.append(Panel("Bottom / Mouth Panel", cabinet_width_mm, cabinet_depth_mm, 1,
                         "Bottom panel — horn mouth exits here"))
    panels.append(Panel("Back Panel", cabinet_width_mm, cabinet_height_mm, 1,
                         "Rear panel"))
    panels.append(Panel("Front / Driver Baffle", cabinet_width_mm, cabinet_height_mm, 1,
                         f"Cut driver hole: ⌀{p.cone_diameter_mm:.0f} mm ({p.cone_diameter_inch:.1f}\")"))

    # Internal fold dividers
    for i in range(N_FOLDS - 1):
        panels.append(Panel(
            f"Fold Divider {i + 1}",
            interior_width,
            cabinet_depth_mm - t,
            1,
            f"Horizontal divider between fold {i + 1} and fold {i + 2}",
        ))

    # Fold splitters (vertical panels creating the U-turn channels)
    for i in range(N_FOLDS - 1):
        # Alternate: splitter attaches to back or front wall
        side = "back" if i % 2 == 0 else "front"
        splitter_depth = cabinet_depth_mm - back_chamber_depth_mm - t * 2
        panels.append(Panel(
            f"Fold Splitter {i + 1}",
            splitter_depth,
            fold_heights_mm[i],
            1,
            f"Vertical channel guide, attached to {side} wall",
        ))

    # Back chamber
    panels.append(Panel(
        "Back Chamber Divider",
        cabinet_width_mm - 2 * t,
        back_chamber_depth_mm,
        1,
        f"Separates back chamber ({back_chamber_vol_l:.1f} L) from horn throat",
    ))

    actual_fc = effective_cutoff(horn.mouth_area_m2)
    notes = [
        f"Horn cutoff frequency: {actual_fc:.0f} Hz (practical, given {cabinet_width_mm:.0f} mm cabinet width)",
        f"Corner-loaded (placed in room corner) extends effective mouth area and lowers cutoff "
        f"by 1–2 octaves — see Klipsch Klipschorn design.",
        f"Horn path length: {horn.path_length_mm:.0f} mm ({horn.path_length_mm / 25.4:.1f}\")",
        f"Throat area: {horn.throat_area_m2 * 1e4:.1f} cm² (matches driver Sd = {p.sd:.1f} cm²)",
        f"Mouth area: {horn.mouth_area_m2 * 1e4:.0f} cm² "
        f"(≈{math.sqrt(horn.mouth_area_m2) * 100:.0f} × {math.sqrt(horn.mouth_area_m2) * 100:.0f} cm)",
        f"Back chamber volume: {back_chamber_vol_l:.1f} L (15% of Vas = {p.vas:.1f} L)",
        f"All dimensions assume {material_mm:.0f} mm material thickness.",
        "Recommended material: 18–19 mm birch plywood or MDF.",
        "Use wood glue + 50 mm screws at 150 mm centres on all joints.",
        "Seal all internal joints with silicone or acoustic sealant.",
    ]

    return FrontLoadedDesign(
        driver=p,
        horn=horn,
        material_mm=material_mm,
        cabinet_width_mm=cabinet_width_mm,
        cabinet_height_mm=cabinet_height_mm,
        cabinet_depth_mm=cabinet_depth_mm,
        back_chamber_volume_l=back_chamber_vol_l,
        fold_widths_mm=fold_widths_mm,
        fold_heights_mm=fold_heights_mm,
        panels=panels,
        notes=notes,
    )
