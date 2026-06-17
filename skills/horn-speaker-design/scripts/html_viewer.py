"""
Generate a self-contained HTML design report.
Embeds SVG diagrams inline and provides Alibaba sourcing guidance.
"""

from __future__ import annotations
import math
from front_loaded import Panel
from horn_geometry import HornProfile
from ts_params import TSParams, SuitabilityScore
from frequency_response import ResponsePoint, response_summary


def _alibaba_query(horn: HornProfile, topology: str) -> dict:
    """Generate Alibaba search guidance for pre-made horns matching this design."""
    throat_inch = horn.throat_diameter_mm / 25.4
    mouth_inch = horn.mouth_diameter_mm / 25.4
    fc = horn.cutoff_hz
    profile = horn.topology

    # Klipsch-style K-400 / K-402 clones are common
    if fc < 100 and topology == "front-loaded":
        product_hint = "bass horn, folded horn speaker enclosure"
        size_hint = f"{horn.mouth_area_m2 * 10000:.0f} cm² mouth"
    elif fc < 500:
        product_hint = "mid range horn, compression driver horn"
        size_hint = f'{throat_inch:.2f}" throat'
    else:
        product_hint = "tweeter horn, HF horn"
        size_hint = f'{throat_inch:.2f}" throat'

    search_query = (
        f"{profile} horn speaker {throat_inch:.2f} inch throat "
        f"{fc:.0f}Hz aluminum"
    )

    specs_to_verify = [
        f"Throat diameter: ≥ {horn.throat_diameter_mm:.0f} mm ({throat_inch:.2f}\")",
        f"Mouth area: ≥ {horn.mouth_area_m2 * 1e4:.0f} cm² ({mouth_inch:.1f}\" diameter equiv.)",
        f"Cutoff frequency: ≤ {fc:.0f} Hz (lower is better)",
        f"Horn profile: {profile} or tractrix",
        "Material: cast aluminum or fiberglass (avoid thin plastic below 500 Hz)",
        "Throat thread: check 1\" or 1.4\" compression driver compatibility if applicable",
    ]

    similar_products = []
    if fc <= 100 and topology == "front-loaded":
        similar_products = [
            "Klipsch K-402 horn (clone) — large tractrix mid-bass horn",
            "JBL 2350A / 2380A folded horn — Klipsch-style bass bins",
            'Search: "bass horn enclosure" + mouth dimensions',
        ]
    elif 100 < fc <= 800:
        similar_products = [
            "Klipsch K-400 / K-500 medium horn (clone) — 1.4\" throat",
            "JBL 2370 / 2380 pattern control horn",
            'Search: "compression driver horn" + throat size',
        ]
    else:
        similar_products = [
            "Klipsch K-77 tweeter horn (clone)",
            "1\" throat aluminum tweeter horn",
            'Search: "HF horn tweeter" + throat diameter',
        ]

    return {
        "search_query": search_query,
        "product_hint": product_hint,
        "size_hint": size_hint,
        "specs_to_verify": specs_to_verify,
        "similar_products": similar_products,
    }


def build_html(
    p: TSParams,
    topology: str,
    horn: HornProfile,
    panels: list[Panel],
    scores: list[SuitabilityScore],
    response_points: list[ResponsePoint],
    notes: list[str],
    cross_section_svg: str,
    cutting_svg: str,
    cabinet_dims: tuple[float, float, float],  # W, H, D mm
    has_dxf: bool = False,
    has_pdf: bool = False,
) -> str:
    """Build a self-contained HTML report."""

    W, H, D = cabinet_dims
    alibaba = _alibaba_query(horn, topology)
    resp_summary = response_summary(response_points)

    # Frequency response inline SVG
    from svg_generator import response_svg
    resp_svg_str = response_svg(
        [pt.freq_hz for pt in response_points],
        [pt.spl_db for pt in response_points],
        title=f"Estimated Response — {topology.replace('-', ' ').title()} Horn",
    )

    def score_bar(score: float) -> str:
        filled = int(round(score))
        return "█" * filled + "░" * (10 - filled)

    scores_html = "".join(
        f'<tr><td>{s.topology}</td><td style="font-family:monospace">{score_bar(s.score)}</td>'
        f'<td>{s.score:.1f}/10</td></tr>'
        for s in scores
    )
    reasons_html = ""
    for s in scores:
        if s.reasons:
            reasons_html += f"<li><b>{s.topology}</b>: {'; '.join(s.reasons)}</li>"
        if s.warnings:
            reasons_html += (
                f"<li style='color:#c00'><b>{s.topology} warnings</b>: "
                f"{'; '.join(s.warnings)}</li>"
            )

    panels_html = "".join(
        f"<tr><td>{p.name}</td>"
        f"<td>{p.width_mm:.0f} mm<br><small>({p.width_inch:.2f}\")</small></td>"
        f"<td>{p.height_mm:.0f} mm<br><small>({p.height_inch:.2f}\")</small></td>"
        f"<td>{p.quantity}</td><td>{p.notes}</td></tr>"
        for p in panels
    )

    notes_html = "".join(f"<li>{n}</li>" for n in notes)
    alibaba_specs_html = "".join(f"<li>{s}</li>" for s in alibaba["specs_to_verify"])
    alibaba_similar_html = "".join(f"<li>{s}</li>" for s in alibaba["similar_products"])

    dxf_row = '<tr><td>DXF</td><td>cutting-diagrams.dxf</td><td>CNC / CAD import</td></tr>' if has_dxf else ""
    pdf_row = '<tr><td>PDF</td><td>cutting-diagrams.pdf</td><td>Print / workshop use</td></tr>' if has_pdf else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Horn Speaker Design Report</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 0; background: #F7F5F0; color: #222; }}
  .header {{ background: #1a1a2e; color: #EEE; padding: 24px 40px; }}
  .header h1 {{ margin: 0 0 4px; font-size: 22px; }}
  .header p {{ margin: 0; opacity: .7; font-size: 13px; }}
  .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; padding: 24px 40px; }}
  @media(max-width:900px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  .card {{ background: #fff; border-radius: 8px; box-shadow: 0 2px 8px #0002; padding: 20px; }}
  .card h2 {{ margin: 0 0 14px; font-size: 15px; text-transform: uppercase;
              letter-spacing: .05em; color: #555; border-bottom: 2px solid #E8E0D4;
              padding-bottom: 8px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ background: #F0EBE3; padding: 6px 8px; text-align: left; font-weight: 600; }}
  td {{ padding: 5px 8px; border-bottom: 1px solid #F0EBE3; vertical-align: top; }}
  .kv td:first-child {{ font-weight: 600; width: 45%; color: #555; }}
  .metric {{ font-size: 28px; font-weight: 700; color: #1a1a2e; }}
  .metric small {{ font-size: 13px; font-weight: 400; color: #888; }}
  .badge {{ display:inline-block; padding: 2px 8px; border-radius: 12px;
            font-size: 11px; font-weight: 600; }}
  .badge-blue {{ background: #D0E8FF; color: #0044AA; }}
  .badge-green {{ background: #D0F0D8; color: #006622; }}
  .full-width {{ grid-column: 1 / -1; }}
  .note {{ background: #FFFBE6; border-left: 4px solid #F0C040; padding: 10px 14px;
           font-size: 13px; border-radius: 0 6px 6px 0; margin: 4px 0; }}
  .alibaba {{ background: #FF6A00; color: #fff; padding: 2px 8px;
              border-radius: 4px; font-family: monospace; font-size: 12px; }}
  code {{ background: #F0EBE3; padding: 2px 6px; border-radius: 3px; font-size: 12px; }}
  svg {{ max-width: 100%; height: auto; }}
  .section-full {{ padding: 0 40px 24px; }}
</style>
</head>
<body>
<div class="header">
  <h1>🔊 Horn-Loaded Loudspeaker Design</h1>
  <p>Topology: <b>{topology.replace('-', ' ').title()}</b>
     &nbsp;·&nbsp; Driver Fs={p.fs:.0f} Hz · Qts={p.qts:.2f} · Vas={p.vas:.1f} L
     &nbsp;·&nbsp; SPL {p.spl:.0f} dB/W/m</p>
</div>

<div class="grid">

  <!-- Cabinet Overview -->
  <div class="card">
    <h2>Cabinet Dimensions</h2>
    <div style="display:flex;gap:20px;margin-bottom:14px">
      <div><div class="metric">{W:.0f}<small> mm</small></div><div>Width ({W/25.4:.1f}")</div></div>
      <div><div class="metric">{H:.0f}<small> mm</small></div><div>Height ({H/25.4:.1f}")</div></div>
      <div><div class="metric">{D:.0f}<small> mm</small></div><div>Depth ({D/25.4:.1f}")</div></div>
    </div>
    <table class="kv">
      <tr><td>Horn topology</td><td><span class="badge badge-blue">{horn.topology}</span></td></tr>
      <tr><td>Cutoff frequency</td><td>{horn.cutoff_hz:.0f} Hz</td></tr>
      <tr><td>Horn path length</td><td>{horn.path_length_mm:.0f} mm ({horn.path_length_mm/25.4:.1f}")</td></tr>
      <tr><td>Throat ⌀</td><td>{horn.throat_diameter_mm:.0f} mm ({horn.throat_diameter_inch:.2f}")</td></tr>
      <tr><td>Mouth ⌀ equiv.</td><td>{horn.mouth_diameter_mm:.0f} mm</td></tr>
      <tr><td>Mouth area</td><td>{horn.mouth_area_m2*1e4:.0f} cm²</td></tr>
    </table>
  </div>

  <!-- Driver Suitability -->
  <div class="card">
    <h2>Driver Suitability</h2>
    <table>
      <tr><th>Topology</th><th>Score</th><th>Rating</th></tr>
      {scores_html}
    </table>
    <ul style="font-size:12px;margin-top:12px;padding-left:18px">
      {reasons_html}
    </ul>
  </div>

  <!-- Estimated Response -->
  <div class="card full-width">
    <h2>Estimated Frequency Response</h2>
    <p style="font-size:12px;color:#888;margin:0 0 8px">
      Simplified analytic model — use as a design guide, not a measurement.
      F3 low: <b>{resp_summary['f3_low_hz']:.0f} Hz</b> &nbsp;
      F3 high: <b>{resp_summary['f3_high_hz']:.0f} Hz</b> &nbsp;
      Peak SPL: <b>{resp_summary['peak_spl_db']:.0f} dB</b>
    </p>
    {resp_svg_str}
  </div>

  <!-- Horn Cross-Section -->
  <div class="card full-width">
    <h2>Horn Cross-Section Profile</h2>
    {cross_section_svg}
  </div>

</div>

<!-- Cutting Diagrams -->
<div class="section-full">
  <div class="card">
    <h2>Cutting Diagrams — Panel Layout</h2>
    <p style="font-size:12px;color:#888;margin:0 0 10px">
      Drawn at ~1:5.5 scale. All dimensions include material thickness.
      Download DXF/PDF for workshop use.
    </p>
    {cutting_svg}
  </div>
</div>

<div class="grid">

  <!-- Bill of Materials -->
  <div class="card full-width">
    <h2>Bill of Materials</h2>
    <table>
      <tr>
        <th>Part</th><th>Width</th><th>Height</th><th>Qty</th><th>Notes</th>
      </tr>
      {panels_html}
    </table>
    <p style="font-size:12px;color:#888;margin-top:10px">
      Total panels: {sum(p.quantity for p in panels)} pieces.
      Estimated: {sum(p.width_mm * p.height_mm * p.quantity for p in panels) / 1e6:.2f} m² of sheet material.
    </p>
  </div>

  <!-- Build Notes -->
  <div class="card">
    <h2>Build Notes</h2>
    <ul style="font-size:13px;line-height:1.7;padding-left:18px">
      {notes_html}
    </ul>
  </div>

  <!-- Downloads -->
  <div class="card">
    <h2>Downloads</h2>
    <table>
      <tr><th>Format</th><th>File</th><th>Use</th></tr>
      <tr><td>SVG</td><td>cutting-diagrams.svg</td><td>Web / Inkscape / Illustrator</td></tr>
      {dxf_row}
      {pdf_row}
      <tr><td>JSON</td><td>design-params.json</td><td>All computed dimensions</td></tr>
    </table>
  </div>

  <!-- Alibaba Sourcing -->
  <div class="card full-width">
    <h2>🛒 Pre-Made Horn Sourcing (Alibaba)</h2>
    <p style="font-size:13px">
      Instead of building the horn from scratch, search Alibaba for pre-made horns.
      Use this search query as a starting point:
    </p>
    <p><span class="alibaba">{alibaba['search_query']}</span></p>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:12px">
      <div>
        <b style="font-size:13px">Specifications to verify before purchasing:</b>
        <ul style="font-size:12px;line-height:1.8;margin-top:6px;padding-left:16px">
          {alibaba_specs_html}
        </ul>
      </div>
      <div>
        <b style="font-size:13px">Known compatible product lines:</b>
        <ul style="font-size:12px;line-height:1.8;margin-top:6px;padding-left:16px">
          {alibaba_similar_html}
        </ul>
        <div class="note" style="margin-top:10px">
          ⚠️ Always request the horn's frequency response plot and throat dimensions
          from the supplier before ordering.
        </div>
      </div>
    </div>
  </div>

</div>

<div style="padding:16px 40px 32px;font-size:11px;color:#999">
  Generated by horn-speaker-design skill · OpenClaw · Calculations are approximate —
  verify with acoustic simulation software (Hornresp, ABEC) before building.
</div>
</body>
</html>"""
