"""SVG cutting diagram generator for horn speaker panels."""

from __future__ import annotations
import math
from front_loaded import Panel

# SVG canvas: A0 equivalent virtual sheet
PAGE_W = 2384  # px at 96 dpi ≈ A0 width
PAGE_H = 3370
MARGIN = 60
LABEL_H = 32
GAP = 20
SCALE = 0.18  # mm → px (0.18 means 1 mm = 0.18 px; panels are drawn at ~1:5.5 scale)
PANEL_FILL = "#F5F0E8"
PANEL_STROKE = "#2C2C2C"
DIM_COLOR = "#0055AA"
NOTE_COLOR = "#555555"
GRAIN_COLOR = "#CC8844"


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _px(mm: float) -> float:
    return mm * SCALE


class SVGCanvas:
    def __init__(self, w: float, h: float):
        self.w = w
        self.h = h
        self._parts: list[str] = []

    def rect(self, x, y, w, h, fill=PANEL_FILL, stroke=PANEL_STROKE, stroke_w=2, rx=3):
        self._parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_w}" rx="{rx}"/>'
        )

    def text(self, x, y, msg, size=13, color="#000", bold=False, anchor="middle"):
        weight = "bold" if bold else "normal"
        self._parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-family="monospace" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{_esc(msg)}</text>'
        )

    def line(self, x1, y1, x2, y2, color=DIM_COLOR, dash="", stroke_w=1.2):
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self._parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{color}" stroke-width="{stroke_w}"{dash_attr}/>'
        )

    def arrow_dim(self, x1, y, x2, label: str, above: bool = True):
        """Horizontal dimension arrow."""
        dy = -18 if above else 18
        self.line(x1, y + dy, x2, y + dy, DIM_COLOR)
        # Arrow heads
        for xi in [x1, x2]:
            d = 5 if xi == x1 else -5
            self.line(xi, y + dy, xi + d, y + dy - 4, DIM_COLOR)
            self.line(xi, y + dy, xi + d, y + dy + 4, DIM_COLOR)
        mid = (x1 + x2) / 2
        self.text(mid, y + dy - 5 if above else y + dy + 14, label, size=11, color=DIM_COLOR)

    def vdim(self, x, y1, y2, label: str, right: bool = True):
        """Vertical dimension arrow."""
        dx = 18 if right else -18
        self.line(x + dx, y1, x + dx, y2, DIM_COLOR)
        for yi in [y1, y2]:
            d = 5 if yi == y1 else -5
            self.line(x + dx, yi, x + dx - 4, yi + d, DIM_COLOR)
            self.line(x + dx, yi, x + dx + 4, yi + d, DIM_COLOR)
        mid = (y1 + y2) / 2
        self.text(x + dx + 22, mid + 4, label, size=11, color=DIM_COLOR, anchor="start")

    def grain_arrow(self, cx, cy, length=40):
        """Horizontal grain direction arrow."""
        half = length / 2
        self.line(cx - half, cy, cx + half, cy, GRAIN_COLOR, stroke_w=1.5)
        self.line(cx + half, cy, cx + half - 8, cy - 5, GRAIN_COLOR, stroke_w=1.5)
        self.line(cx + half, cy, cx + half - 8, cy + 5, GRAIN_COLOR, stroke_w=1.5)

    def render(self, title="Horn Speaker Cutting Diagram") -> str:
        header = (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}">\n'
            f'<rect width="{self.w}" height="{self.h}" fill="#FAFAFA"/>\n'
            f'<text x="{self.w / 2:.0f}" y="40" font-size="22" font-weight="bold" '
            f'font-family="sans-serif" text-anchor="middle" fill="#111">{_esc(title)}</text>\n'
        )
        legend = (
            f'<text x="{MARGIN}" y="{self.h - 30}" font-size="11" font-family="monospace" '
            f'fill="{NOTE_COLOR}">Scale: ~1:5.5  |  All dimensions: mm (inches)  |  '
            f'Grain direction: {chr(0x2192)}</text>\n'
        )
        return header + "\n".join(self._parts) + "\n" + legend + "\n</svg>"


def panels_to_svg(
    panels: list[Panel],
    title: str = "Horn Speaker — Cutting Diagram",
) -> str:
    """Pack panels onto SVG sheets and return SVG string."""
    canvas = SVGCanvas(PAGE_W, PAGE_H)

    x_cursor = MARGIN
    y_cursor = MARGIN + 60  # leave room for title
    row_max_h = 0

    for panel in panels:
        w_px = _px(panel.width_mm)
        h_px = _px(panel.height_mm)

        # Wrap to next row if we overflow
        if x_cursor + w_px + MARGIN > PAGE_W:
            x_cursor = MARGIN
            y_cursor += row_max_h + GAP + LABEL_H * 2
            row_max_h = 0

        # Draw panel
        canvas.rect(x_cursor, y_cursor, w_px, h_px)

        # Part name
        cx = x_cursor + w_px / 2
        cy = y_cursor + h_px / 2
        canvas.text(cx, cy - 10, panel.name, size=12, bold=True)
        if panel.quantity > 1:
            canvas.text(cx, cy + 8, f"×{panel.quantity}", size=11, color="#555")

        # Width dimension
        w_label = f"{panel.width_mm:.0f} mm ({panel.width_inch:.2f}\")"
        canvas.arrow_dim(x_cursor, y_cursor, x_cursor + w_px, w_label, above=True)

        # Height dimension
        h_label = f"{panel.height_mm:.0f} mm ({panel.height_inch:.2f}\")"
        canvas.vdim(x_cursor + w_px, y_cursor, y_cursor + h_px, h_label, right=True)

        # Grain arrow
        canvas.grain_arrow(cx, cy + 22)

        # Notes below panel
        if panel.notes:
            canvas.text(x_cursor, y_cursor + h_px + 14, panel.notes, size=10,
                        color=NOTE_COLOR, anchor="start")

        x_cursor += w_px + GAP + 55  # leave room for right-side dimension label
        row_max_h = max(row_max_h, h_px)

    return canvas.render(title)


def horn_cross_section_svg(
    profile_points: list[tuple[float, float]],
    cutoff_hz: float,
    path_length_mm: float,
    throat_dia_mm: float,
    mouth_dia_mm: float,
    title: str = "Horn Cross-Section Profile",
) -> str:
    """Generate an SVG showing the horn's radial cross-section."""
    W, H = 700, 340
    MX, MY = 60, 40
    PW, PH = W - MX * 2, H - MY * 2 - 40

    max_r_mm = mouth_dia_mm / 2
    r_scale = PH / 2 / max(max_r_mm, 1)
    x_scale = PW / max(path_length_mm, 1)
    cx_base = MX
    cy_mid = MY + PH / 2 + 40

    lines_top = []
    lines_bot = []
    for x_m, area_m2 in profile_points:
        x_mm = x_m * 1000
        r_mm = math.sqrt(area_m2 / math.pi) * 1000
        px = cx_base + x_mm * x_scale
        py_top = cy_mid - r_mm * r_scale
        py_bot = cy_mid + r_mm * r_scale
        lines_top.append(f"{px:.1f},{py_top:.1f}")
        lines_bot.append(f"{px:.1f},{py_bot:.1f}")

    poly_top = " ".join(lines_top)
    poly_bot = " ".join(lines_bot)
    # Filled shape between top and bottom curves
    all_pts = lines_top + list(reversed(lines_bot))
    poly_fill = " ".join(all_pts)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="{W}" height="{H}">',
        f'<rect width="{W}" height="{H}" fill="#FAFAFA"/>',
        f'<text x="{W // 2}" y="28" font-size="15" font-weight="bold" '
        f'font-family="sans-serif" text-anchor="middle">{_esc(title)}</text>',
        # Filled horn profile
        f'<polygon points="{poly_fill}" fill="#D4E8F0" stroke="none"/>',
        # Outline curves
        f'<polyline points="{poly_top}" fill="none" stroke="#2266AA" stroke-width="2"/>',
        f'<polyline points="{poly_bot}" fill="none" stroke="#2266AA" stroke-width="2"/>',
        # Centreline
        f'<line x1="{cx_base}" y1="{cy_mid}" x2="{cx_base + path_length_mm * x_scale:.1f}" '
        f'y1="{cy_mid}" y2="{cy_mid}" stroke="#AAA" stroke-width="1" stroke-dasharray="6,4"/>',
        # Labels
        f'<text x="{cx_base}" y="{cy_mid + PH / 2 + 58}" font-size="11" '
        f'font-family="monospace" fill="#555">Throat ⌀{throat_dia_mm:.0f} mm</text>',
        f'<text x="{cx_base + path_length_mm * x_scale:.0f}" y="{cy_mid + PH / 2 + 58}" '
        f'font-size="11" font-family="monospace" fill="#555" text-anchor="end">'
        f'Mouth ⌀{mouth_dia_mm:.0f} mm</text>',
        f'<text x="{cx_base + path_length_mm * x_scale / 2:.0f}" y="{H - 8}" '
        f'font-size="11" font-family="monospace" fill="#0055AA" text-anchor="middle">'
        f'Path {path_length_mm:.0f} mm · fc = {cutoff_hz:.0f} Hz</text>',
        "</svg>",
    ]
    return "\n".join(svg)


def response_svg(
    freq_hz: list[float],
    spl_db: list[float],
    title: str = "Estimated Frequency Response",
) -> str:
    """Generate an SVG frequency response chart (log scale)."""
    W, H = 700, 280
    MX, MY = 70, 30
    PW, PH = W - MX - 20, H - MY - 50

    f_min, f_max = freq_hz[0], freq_hz[-1]
    spl_min = min(spl_db) - 3
    spl_max = max(spl_db) + 3

    def fx(f):
        return MX + math.log10(f / f_min) / math.log10(f_max / f_min) * PW

    def fy(spl):
        return MY + (spl_max - spl) / (spl_max - spl_min) * PH

    pts = " ".join(f"{fx(f):.1f},{fy(s):.1f}" for f, s in zip(freq_hz, spl_db))

    # Grid lines at decade frequencies
    grid = []
    for f in [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]:
        if f_min <= f <= f_max:
            gx = fx(f)
            grid.append(f'<line x1="{gx:.1f}" y1="{MY}" x2="{gx:.1f}" y2="{MY + PH}" '
                        f'stroke="#DDD" stroke-width="1"/>')
            grid.append(f'<text x="{gx:.1f}" y="{MY + PH + 18}" font-size="10" '
                        f'font-family="monospace" fill="#888" text-anchor="middle">'
                        f'{"{}k".format(f // 1000) if f >= 1000 else str(f)}</text>')

    spl_lines = []
    for spl_step in range(int(spl_min), int(spl_max) + 1, 6):
        gy = fy(spl_step)
        spl_lines.append(f'<line x1="{MX}" y1="{gy:.1f}" x2="{MX + PW}" y2="{gy:.1f}" '
                          f'stroke="#EEE" stroke-width="1"/>')
        spl_lines.append(f'<text x="{MX - 6}" y="{gy + 4:.1f}" font-size="10" '
                          f'font-family="monospace" fill="#888" text-anchor="end">{spl_step}</text>')

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="{W}" height="{H}">',
        f'<rect width="{W}" height="{H}" fill="#FAFAFA"/>',
        f'<text x="{W // 2}" y="22" font-size="14" font-weight="bold" '
        f'font-family="sans-serif" text-anchor="middle">{_esc(title)}</text>',
        *grid,
        *spl_lines,
        f'<polyline points="{pts}" fill="none" stroke="#CC3300" stroke-width="2.5"/>',
        f'<text x="{MX + PW + 10}" y="{MY + PH // 2}" font-size="10" '
        f'font-family="monospace" fill="#555" writing-mode="vertical-rl">SPL (dB)</text>',
        f'<text x="{MX + PW // 2}" y="{H - 4}" font-size="11" '
        f'font-family="monospace" fill="#555" text-anchor="middle">Frequency (Hz)</text>',
        "</svg>",
    ]
    return "\n".join(svg)
