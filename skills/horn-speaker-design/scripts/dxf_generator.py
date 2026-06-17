"""DXF cutting file generator using ezdxf."""

from __future__ import annotations
from front_loaded import Panel

try:
    import ezdxf
    from ezdxf.enums import TextEntityAlignment
    HAS_EZDXF = True
except ImportError:
    HAS_EZDXF = False


def panels_to_dxf(panels: list[Panel], output_path: str) -> str:
    """
    Write panels to a DXF file.
    Each panel gets its own layer (PANEL_<name>).
    Returns a status message.
    """
    if not HAS_EZDXF:
        return "ezdxf not installed — run: pip install ezdxf"

    doc = ezdxf.new(dxfversion="R2010")
    doc.header["$INSUNITS"] = 4  # millimetres

    msp = doc.modelspace()

    x_offset = 0.0
    PANEL_GAP = 20.0  # mm between panels in the DXF layout

    for panel in panels:
        import re
        safe_name = re.sub(r"[^A-Za-z0-9_]", "_", panel.name.upper())[:30]
        layer_name = f"P_{safe_name}"
        doc.layers.add(layer_name, color=1)

        for copy_idx in range(panel.quantity):
            x0 = x_offset + copy_idx * (panel.width_mm + PANEL_GAP)
            y0 = 0.0
            x1 = x0 + panel.width_mm
            y1 = y0 + panel.height_mm

            # Panel outline as a closed lwpolyline
            msp.add_lwpolyline(
                [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)],
                close=True,
                dxfattribs={"layer": layer_name, "color": 1},
            )

            # Part label centred
            cx = (x0 + x1) / 2
            cy = (y0 + y1) / 2
            msp.add_text(
                panel.name,
                dxfattribs={
                    "layer": layer_name,
                    "height": max(panel.height_mm * 0.06, 5),
                    "color": 3,
                },
            ).set_placement((cx, cy + 5), align=TextEntityAlignment.CENTER)

            if panel.quantity > 1:
                msp.add_text(
                    f"x{panel.quantity} (part {copy_idx + 1})",
                    dxfattribs={
                        "layer": layer_name,
                        "height": max(panel.height_mm * 0.045, 4),
                        "color": 7,
                    },
                ).set_placement((cx, cy - max(panel.height_mm * 0.08, 6)),
                                 align=TextEntityAlignment.CENTER)

            # Width dimension
            msp.add_linear_dim(
                base=(cx, y0 - 15),
                p1=(x0, y0),
                p2=(x1, y0),
                dimstyle="EZDXF",
                dxfattribs={"layer": "DIMENSIONS"},
            ).render()

            # Height dimension
            msp.add_linear_dim(
                base=(x1 + 15, (y0 + y1) / 2),
                p1=(x1, y0),
                p2=(x1, y1),
                angle=90,
                dimstyle="EZDXF",
                dxfattribs={"layer": "DIMENSIONS"},
            ).render()

        x_offset += (panel.width_mm + PANEL_GAP) * panel.quantity + PANEL_GAP * 2

    doc.layers.add("DIMENSIONS", color=5)
    doc.saveas(output_path)
    return f"DXF saved: {output_path}"
