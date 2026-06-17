---
name: orchestral-sheet-to-midi
description: Split an orchestral score into one MIDI file per instrument part, ready for Ableton Live with VST string libraries (e.g. Spitfire BBCSO, NI Session Strings). Accepts MusicXML (.xml, .mxl) or MuseScore (.mscz) files. Use this when the user wants to extract individual parts from an orchestral score — e.g. Violin I, Violin II, Viola, Cello, Contrabass from Beethoven's 7th Symphony.
metadata:
  {
    "openclaw":
      {
        "emoji": "🎼",
        "requires": { "bins": ["uv"] },
        "install":
          [
            {
              "id": "uv-brew",
              "kind": "brew",
              "formula": "uv",
              "bins": ["uv"],
              "label": "Install uv (brew)",
            },
          ],
      },
  }
---

# orchestral-sheet-to-midi

Convert an orchestral score into one MIDI file per instrument part.

## Run

```bash
uv run {baseDir}/scripts/convert.py /path/to/score.xml
```

With options:

```bash
# Override output directory
uv run {baseDir}/scripts/convert.py score.xml --out-dir ~/Desktop/midi-out

# Also produce a ZIP archive of all MIDI files
uv run {baseDir}/scripts/convert.py score.xml --zip

# Also produce a combined strings-only MIDI (Violin I/II, Viola, Cello, Bass merged)
uv run {baseDir}/scripts/convert.py score.xml --group-strings

# MuseScore file (requires mscore on PATH)
uv run {baseDir}/scripts/convert.py score.mscz
```

## Input formats

- **MusicXML**: `.xml`, `.musicxml`, `.mxl` — parsed directly, no conversion needed. Available free from IMSLP.
- **MuseScore**: `.mscz` — converted to MusicXML via `mscore -o output.xml input.mscz`

## Output

- One `NN-Instrument_Name.mid` per part (e.g. `01-Violin_I.mid`, `04-Violoncello.mid`)
- `manifest.json` — track index, instrument name, filename, GM program number
- Optional: `strings.mid` (if `--group-strings`)
- Optional: `midi-files.zip` (if `--zip`)
- Files go to `~/Projects/tmp/orchestral-sheet-to-midi-TIMESTAMP/` (or `./tmp/...` fallback)
- Prints `MEDIA: /absolute/path` for each file created

## Notes

- music21 auto-assigns GM program numbers from the score metadata (Violin I → 40, Cello → 42, etc.)
- MuseScore install: `brew install --cask musescore` (macOS) — the `mscore` binary must be on PATH
- Free MusicXML scores for Beethoven's 7th: search IMSLP for "Symphony No. 7 MusicXML"
- Part names in some scores use Italian spellings ("Violino I", "Violoncello") — the string detector handles these
