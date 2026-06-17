"""PDF cutting sheet generator using fpdf2."""

from __future__ import annotations
import math
from front_loaded import Panel

try:
    from fpdf import FPDF
    HAS_FPDF = True
except BaseException:
    HAS_FPDF = False

# A4: 210 × 297 mm
PAGE_W = 210.0
PAGE_H = 297.0
MARGIN = 12.0
SCALE = 0.06  # mm → mm on paper (1:~16 scale — fit many panels per page)
MIN_PANEL_H = 18.0  # minimum drawn height for readability


def panels_to_pdf(
    panels: list[Panel],
    output_path: str,
    title: str = "Horn Speaker — Cutting Diagrams",
    notes: list[str] | None = None,
) -> str:
    if not HAS_FPDF:
        return "fpdf2 not installed — run: pip install fpdf2"

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=MARGIN)
    pdf.add_page()

    # Title
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, title, ln=True, align="C")
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(0, 5, "Scale ~1:16  |  Dimensions in mm (inches)  |  Material thickness not deducted",
             ln=True, align="C")
    pdf.ln(4)

    x_cursor = MARGIN
    y_cursor = pdf.get_y()
    row_max_h = 0.0
    usable_w = PAGE_W - 2 * MARGIN

    for panel in panels:
        w = max(panel.width_mm * SCALE, 25.0)
        h = max(panel.height_mm * SCALE, MIN_PANEL_H)
        label_h = 14.0  # space below panel for labels + dims

        # Wrap to next row
        if x_cursor + w + 10 > PAGE_W - MARGIN:
            x_cursor = MARGIN
            y_cursor += row_max_h + label_h + 4
            row_max_h = 0.0
            if y_cursor + h + label_h > PAGE_H - MARGIN:
                pdf.add_page()
                y_cursor = MARGIN + 20

        # Draw panel rectangle
        pdf.set_fill_color(240, 235, 220)
        pdf.set_draw_color(50, 50, 50)
        pdf.set_line_width(0.4)
        pdf.rect(x_cursor, y_cursor, w, h, style="FD")

        # Part name (truncated)
        pdf.set_font("Helvetica", "B", 7)
        name_disp = panel.name[:20]
        pdf.set_xy(x_cursor, y_cursor + h / 2 - 3)
        pdf.cell(w, 5, name_disp, align="C")

        if panel.quantity > 1:
            pdf.set_font("Helvetica", "", 6)
            pdf.set_xy(x_cursor, y_cursor + h / 2 + 3)
            pdf.cell(w, 4, f"×{panel.quantity}", align="C")

        # Width dimension below
        pdf.set_font("Helvetica", "", 6)
        pdf.set_text_color(0, 60, 160)
        w_label = f'{panel.width_mm:.0f}mm ({panel.width_inch:.1f}")'
        pdf.set_xy(x_cursor, y_cursor + h + 1)
        pdf.cell(w, 4, w_label, align="C")

        # Height dimension
        h_label = f'{panel.height_mm:.0f}mm ({panel.height_inch:.1f}")'
        pdf.set_xy(x_cursor + w + 1, y_cursor + h / 2 - 2)
        pdf.set_font("Helvetica", "", 5)
        pdf.cell(12, 4, h_label[:14])

        pdf.set_text_color(0, 0, 0)
        x_cursor += w + 16
        row_max_h = max(row_max_h, h)

    # Bill of Materials page
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Bill of Materials", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 8)
    col_w = [60, 25, 25, 25, 65]
    headers = ["Part Name", "W (mm)", "H (mm)", "Qty", "Notes"]
    for i, h_text in enumerate(headers):
        pdf.cell(col_w[i], 7, h_text, border=1, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 7)
    total_area_mm2 = 0.0
    for panel in panels:
        row = [
            panel.name[:38],
            f"{panel.width_mm:.0f}",
            f"{panel.height_mm:.0f}",
            str(panel.quantity),
            panel.notes[:45] if panel.notes else "",
        ]
        for i, cell_text in enumerate(row):
            pdf.cell(col_w[i], 6, cell_text, border=1)
        pdf.ln()
        total_area_mm2 += panel.width_mm * panel.height_mm * panel.quantity

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    total_m2 = total_area_mm2 / 1e6
    total_sheets = math.ceil(total_m2 / 1.44)  # 1.2 × 1.2 m sheet (typical plywood)
    pdf.cell(0, 6, f"Total panel area: {total_m2:.2f} m²  ≈  {total_sheets} standard sheet(s)", ln=True)

    if notes:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(0, 6, "Build Notes:", ln=True)
        pdf.set_font("Helvetica", "", 8)
        for note in notes:
            pdf.cell(0, 5, f"• {note}", ln=True)

    pdf.output(output_path)
    return f"PDF saved: {output_path}"
