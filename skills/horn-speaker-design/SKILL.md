---
name: horn-speaker-design
description: >
  Design horn-loaded loudspeakers from Thiele-Small (TS) driver parameters.
  Use when: the user provides TS parameters (Fs, Qts, Qes, Qms, Vas, Sd, Xmax, Re, SPL)
  and wants to design a horn speaker cabinet; generate cutting diagrams (SVG, DXF, PDF)
  for a woodworker or CNC operator; estimate the frequency response of a front-loaded
  (Klipsch Heritage style) or back-loaded horn (BLH); or find pre-made horns on Alibaba
  that match a driver's specifications.
  NOT for: conventional sealed or ported (bass reflex) enclosures; crossover design;
  room acoustics or placement optimisation.
homepage: https://en.wikipedia.org/wiki/Horn_loudspeaker
metadata:
  {
    "openclaw":
      {
        "emoji": "📢",
        "requires": { "bins": ["python3"] },
        "install": [
          {
            "id": "python-brew",
            "kind": "brew",
            "formula": "python",
            "bins": ["python3"],
            "label": "Install Python 3 (brew)"
          }
        ]
      }
  }
---

# Horn-Loaded Loudspeaker Designer

Generate horn speaker designs, cutting diagrams, and response estimates from Thiele-Small driver parameters. Supports Klipsch Heritage-style front-loaded horns and back-loaded horns (BLH).

## Dependencies

Install Python libraries before first run:

```bash
pip install numpy ezdxf fpdf2
# or
pip install -r {baseDir}/scripts/requirements.txt
```

`ezdxf` and `fpdf2` are optional — SVG and HTML outputs work without them.

## Quick Start

### From CLI parameters

```bash
python3 {baseDir}/scripts/horn_design.py \
  --fs 45 --qts 0.38 --qes 0.42 --qms 3.8 \
  --vas 28.5 --sd 133 --xmax 5 --re 8 --spl 96 \
  --type both \
  --out-dir ~/horn-designs/my-driver
```

### From a JSON file

Create `driver.json`:
```json
{
  "fs": 45, "qts": 0.38, "qes": 0.42, "qms": 3.8,
  "vas": 28.5, "sd": 133, "xmax": 5, "re": 8, "spl": 96
}
```

Then run:
```bash
python3 {baseDir}/scripts/horn_design.py --params driver.json --type both
```

### Klipsch K-33-E woofer (La Scala / Cornwall bass bin reference)

```bash
python3 {baseDir}/scripts/horn_design.py \
  --fs 27 --qts 0.28 --qes 0.30 --qms 3.7 \
  --vas 290 --sd 855 --xmax 6.5 --re 3.6 --spl 99 \
  --type front-loaded
```

## All Options

| Flag | Default | Description |
|------|---------|-------------|
| `--type` | `both` | `front-loaded`, `back-loaded`, or `both` |
| `--cutoff` | auto | Override horn cutoff frequency (Hz) |
| `--material` | `19` | Panel thickness in mm (19 = 3/4" plywood) |
| `--k-factor` | auto | BLH back-chamber ratio Vb/Vas (0.3–0.5) |
| `--cabinet-width` | auto | Override cabinet width in mm |
| `--out-dir` | `~/horn-speaker-designs` | Output directory |

## Output Files

Each design creates a sub-directory with:

| File | Description |
|------|-------------|
| `design-report.html` | Full interactive report — open in browser |
| `cutting-diagrams.svg` | Panel cutting layout (labeled, dimensioned) |
| `cutting-diagrams.dxf` | CNC-ready DXF file (layers per panel) |
| `cutting-diagrams.pdf` | Print-ready PDF cutting sheet + BOM |
| `design-params.json` | All computed dimensions as JSON |

## Understanding the Output

- **Horn cross-section**: Shows the expanding profile from driver throat to horn mouth
- **Frequency response**: Simplified analytic estimate; use Hornresp for accurate simulation
- **Panel list**: Every piece of wood needed, with W × H in mm and inches
- **Alibaba sourcing**: Pre-made horn specs and search terms to skip the woodwork on the horn flare itself

## TS Parameter Reference

See `references/ts-parameters-guide.md` for what each TS parameter means and ideal ranges per topology.

For full horn acoustics theory, see `references/horn-acoustics.md`.

## Workflow: Driver → Horn → Woodworker

1. **Get TS params** from the driver's datasheet or measure with REW/Limp
2. **Run this script** — it designs the cabinet and scores topology suitability
3. **Open `design-report.html`** in a browser for the full visual report
4. **Send `cutting-diagrams.pdf`** to your woodworker, or `cutting-diagrams.dxf` for CNC
5. **For pre-made horns**: use the Alibaba search query from the HTML report

## Accuracy Note

The frequency response is an analytic approximation useful for comparing designs.
For a build, verify the design in **Hornresp** (free, Windows/Wine) or **ABEC3** before cutting wood.
