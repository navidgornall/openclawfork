#!/usr/bin/env python3
"""
Horn-Loaded Loudspeaker Designer
=================================
Given Thiele-Small parameters for a driver, compute a horn cabinet design,
generate cutting diagrams (SVG, DXF, PDF), estimate frequency response,
and produce an HTML design report.

Usage:
  # From CLI arguments
  python3 horn_design.py \\
      --fs 45 --qts 0.38 --qes 0.42 --qms 3.8 \\
      --vas 28.5 --sd 133 --xmax 5 --re 8 --spl 96 \\
      --type front-loaded --out-dir ./my-horn

  # From JSON file
  python3 horn_design.py --params driver.json --type both --out-dir ./output

  # Klipsch K-33-E woofer example (La Scala / Cornwall bass bin)
  python3 horn_design.py \\
      --fs 27 --qts 0.28 --qes 0.30 --qms 3.7 \\
      --vas 290 --sd 855 --xmax 6.5 --re 3.6 --spl 99 \\
      --type front-loaded
"""

from __future__ import annotations
import argparse
import json
import os
import sys
from pathlib import Path

# Allow importing sibling modules
sys.path.insert(0, str(Path(__file__).parent))

from ts_params import TSParams, load_params, analyze_suitability
from horn_geometry import exponential_horn, recommended_cutoff
from front_loaded import design_front_loaded
from back_loaded import design_back_loaded
from frequency_response import horn_response, sparkline, response_summary
from svg_generator import panels_to_svg, horn_cross_section_svg, response_svg
try:
    from dxf_generator import panels_to_dxf
except BaseException:
    def panels_to_dxf(panels, output_path):
        return "ezdxf not available in this environment"

try:
    from pdf_generator import panels_to_pdf
except BaseException:
    def panels_to_pdf(panels, output_path, title="", notes=None):
        return "fpdf2 not available in this environment"
from html_viewer import build_html


def default_out_dir() -> Path:
    return Path.home() / "horn-speaker-designs"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Horn-loaded loudspeaker designer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    ts = p.add_argument_group("Thiele-Small Parameters")
    ts.add_argument("--params", help="Path to JSON file with TS params (alternative to inline args)")
    ts.add_argument("--fs", type=float, help="Resonant frequency (Hz)")
    ts.add_argument("--qts", type=float, help="Total Q factor")
    ts.add_argument("--qes", type=float, help="Electrical Q")
    ts.add_argument("--qms", type=float, help="Mechanical Q")
    ts.add_argument("--vas", type=float, help="Equivalent compliance volume (liters)")
    ts.add_argument("--sd", type=float, help="Effective piston area (cm²)")
    ts.add_argument("--xmax", type=float, help="Max linear excursion (mm)")
    ts.add_argument("--re", type=float, help="DC resistance (Ω)")
    ts.add_argument("--spl", type=float, help="Sensitivity (dB/W@1m)")
    ts.add_argument("--le", type=float, default=0.5, help="Voice coil inductance (mH, default 0.5)")
    ts.add_argument("--mms", type=float, default=0.0, help="Moving mass (g, auto-computed if 0)")
    ts.add_argument("--bl", type=float, default=0.0, help="Force factor (T·m, auto-computed if 0)")

    design = p.add_argument_group("Design Options")
    design.add_argument("--type", choices=["front-loaded", "back-loaded", "both"],
                        default="both", help="Horn topology to design (default: both)")
    design.add_argument("--cutoff", type=float, default=None,
                        help="Override horn cutoff frequency (Hz)")
    design.add_argument("--material", type=float, default=19.0,
                        help="Panel material thickness in mm (default: 19 = 3/4\" plywood)")
    design.add_argument("--k-factor", type=float, default=None,
                        help="BLH back-chamber ratio Vb/Vas (default: auto from Qts)")
    design.add_argument("--cabinet-width", type=float, default=None,
                        help="Override cabinet width in mm")

    p.add_argument("--out-dir", default=None, help="Output directory (default: ~/horn-speaker-designs)")
    return p.parse_args()


def load_ts(args: argparse.Namespace) -> TSParams:
    if args.params:
        return load_params(args.params)

    required = ["fs", "qts", "qes", "qms", "vas", "sd", "xmax", "re", "spl"]
    missing = [r for r in required if getattr(args, r) is None]
    if missing:
        print(f"ERROR: Missing required parameters: {', '.join(f'--{m}' for m in missing)}")
        print("Provide them as CLI flags or use --params <file.json>")
        sys.exit(1)

    return TSParams(
        fs=args.fs, qts=args.qts, qes=args.qes, qms=args.qms,
        vas=args.vas, sd=args.sd, xmax=args.xmax, re=args.re,
        spl=args.spl, le=args.le, mms=args.mms, bl=args.bl,
    )


def run_design(p: TSParams, topology: str, args: argparse.Namespace, out_dir: Path):
    print(f"\n{'─' * 60}")
    print(f"  Designing {topology.upper()} horn for driver:")
    print(f"  Fs={p.fs:.0f}Hz  Qts={p.qts:.2f}  Vas={p.vas:.1f}L  Sd={p.sd:.0f}cm²  SPL={p.spl:.0f}dB")
    print(f"{'─' * 60}")

    # Select design function
    if topology == "front-loaded":
        design = design_front_loaded(
            p,
            material_mm=args.material,
            target_cutoff_hz=args.cutoff,
            cabinet_width_mm=args.cabinet_width,
        )
        horn = design.horn
        panels = design.panels
        notes = design.notes
        dims = (design.cabinet_width_mm, design.cabinet_height_mm, design.cabinet_depth_mm)
    else:
        design = design_back_loaded(
            p,
            material_mm=args.material,
            target_cutoff_hz=args.cutoff,
            k_factor=args.k_factor,
        )
        horn = design.horn
        panels = design.panels
        notes = design.notes
        dims = (design.cabinet_width_mm, design.cabinet_height_mm, design.cabinet_depth_mm)

    # Suitability scores
    scores = analyze_suitability(p)

    # Frequency response
    resp_pts = horn_response(p, horn, topology)
    resp = response_summary(resp_pts)
    spark = sparkline(resp_pts)

    print(f"\n  Horn profile:    {horn.topology} exponential")
    print(f"  Cutoff (fc):     {horn.cutoff_hz:.0f} Hz")
    print(f"  Path length:     {horn.path_length_mm:.0f} mm ({horn.path_length_mm / 25.4:.1f}\")")
    print(f"  Throat ⌀:        {horn.throat_diameter_mm:.0f} mm ({horn.throat_diameter_inch:.2f}\")")
    print(f"  Mouth area:      {horn.mouth_area_m2 * 1e4:.0f} cm²")
    print(f"\n  Cabinet:         {dims[0]:.0f} × {dims[1]:.0f} × {dims[2]:.0f} mm "
          f"(W × H × D)  ({dims[0]/25.4:.1f}\" × {dims[1]/25.4:.1f}\" × {dims[2]/25.4:.1f}\")")
    print(f"\n  Est. response:   {resp['f3_low_hz']:.0f} Hz – {resp['f3_high_hz']:.0f} Hz (-3dB)")
    print(f"  Peak SPL:        {resp['peak_spl_db']:.0f} dB")
    print(f"  Sparkline 20-20kHz: {spark}")
    print(f"\n  Panels ({len(panels)} types):")
    for panel in panels:
        print(f"    {panel.name:<32} {panel.width_mm:>6.0f} × {panel.height_mm:>6.0f} mm  ×{panel.quantity}")

    # Cross-section SVG
    xs_svg = horn_cross_section_svg(
        profile_points=horn.profile_points,
        cutoff_hz=horn.cutoff_hz,
        path_length_mm=horn.path_length_mm,
        throat_dia_mm=horn.throat_diameter_mm,
        mouth_dia_mm=horn.mouth_diameter_mm,
        title=f"{topology.replace('-', ' ').title()} Horn — Cross-Section",
    )

    # Cutting diagram SVG
    cut_svg = panels_to_svg(panels, title=f"Cutting Diagram — {topology.replace('-', ' ').title()} Horn")

    # Sub-directory per topology
    sub_dir = out_dir / topology
    sub_dir.mkdir(parents=True, exist_ok=True)

    # Write SVG cutting diagram
    svg_path = sub_dir / "cutting-diagrams.svg"
    svg_path.write_text(cut_svg, encoding="utf-8")
    print(f"\n  ✓ SVG: {svg_path}")

    # DXF
    dxf_path = sub_dir / "cutting-diagrams.dxf"
    try:
        dxf_msg = panels_to_dxf(panels, str(dxf_path))
    except BaseException as e:
        dxf_msg = f"DXF generation skipped: {e}"
    has_dxf = dxf_path.exists()
    print(f"  {'✓' if has_dxf else '⚠'} DXF: {dxf_msg}")

    # PDF
    pdf_path = sub_dir / "cutting-diagrams.pdf"
    try:
        pdf_msg = panels_to_pdf(panels, str(pdf_path),
                                 title=f"Horn Speaker — {topology.replace('-', ' ').title()}",
                                 notes=notes)
    except BaseException as e:
        pdf_msg = f"PDF generation skipped: {e}"
    has_pdf = pdf_path.exists()
    print(f"  {'✓' if has_pdf else '⚠'} PDF: {pdf_msg}")

    # HTML report
    html = build_html(
        p=p,
        topology=topology,
        horn=horn,
        panels=panels,
        scores=scores,
        response_points=resp_pts,
        notes=notes,
        cross_section_svg=xs_svg,
        cutting_svg=cut_svg,
        cabinet_dims=dims,
        has_dxf=has_dxf,
        has_pdf=has_pdf,
    )
    html_path = sub_dir / "design-report.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"  ✓ HTML: {html_path}")

    # JSON design params
    params_out = {
        "driver": {
            "fs_hz": p.fs, "qts": p.qts, "qes": p.qes, "qms": p.qms,
            "vas_l": p.vas, "sd_cm2": p.sd, "xmax_mm": p.xmax,
            "re_ohm": p.re, "spl_db": p.spl, "le_mh": p.le,
            "mms_g": round(p.mms, 3), "bl_tm": round(p.bl, 3),
            "cone_diameter_mm": round(p.cone_diameter_mm, 1),
        },
        "horn": {
            "topology": horn.topology,
            "cutoff_hz": round(horn.cutoff_hz, 1),
            "throat_area_m2": round(horn.throat_area_m2, 6),
            "mouth_area_m2": round(horn.mouth_area_m2, 4),
            "path_length_mm": round(horn.path_length_mm, 1),
            "throat_diameter_mm": round(horn.throat_diameter_mm, 1),
            "throat_diameter_inch": round(horn.throat_diameter_inch, 3),
            "mouth_diameter_mm": round(horn.mouth_diameter_mm, 1),
            "flare_constant": round(horn.flare_const, 4),
        },
        "cabinet": {
            "topology": topology,
            "width_mm": round(dims[0], 1),
            "height_mm": round(dims[1], 1),
            "depth_mm": round(dims[2], 1),
            "material_thickness_mm": args.material,
        },
        "response": resp,
        "panels": [
            {
                "name": panel.name,
                "width_mm": round(panel.width_mm, 1),
                "height_mm": round(panel.height_mm, 1),
                "quantity": panel.quantity,
                "notes": panel.notes,
            }
            for panel in panels
        ],
        "notes": notes,
    }
    json_path = sub_dir / "design-params.json"
    json_path.write_text(json.dumps(params_out, indent=2), encoding="utf-8")
    print(f"  ✓ JSON: {json_path}")

    print(f"\n  → Open report: {html_path}")
    return html_path


def main():
    args = parse_args()
    out_dir = Path(args.out_dir) if args.out_dir else default_out_dir()
    out_dir.mkdir(parents=True, exist_ok=True)

    p = load_ts(args)

    print(f"\n{'═' * 60}")
    print("  HORN-LOADED LOUDSPEAKER DESIGNER")
    print(f"{'═' * 60}")
    print(f"  Driver:  Fs={p.fs:.0f}Hz  Qts={p.qts:.2f}  Vas={p.vas:.1f}L")
    print(f"  Output:  {out_dir}")

    scores = analyze_suitability(p)
    print("\n  Suitability scores:")
    for s in scores:
        bar = "█" * int(round(s.score)) + "░" * (10 - int(round(s.score)))
        print(f"    {s.topology:<20} {bar}  {s.score:.1f}/10")

    topologies = (
        ["front-loaded", "back-loaded"] if args.type == "both"
        else [args.type]
    )

    html_paths = []
    for topo in topologies:
        html_path = run_design(p, topo, args, out_dir)
        html_paths.append(html_path)

    print(f"\n{'═' * 60}")
    print("  DONE — open these reports in your browser:")
    for hp in html_paths:
        print(f"    {hp}")
    print(f"{'═' * 60}\n")


if __name__ == "__main__":
    main()
