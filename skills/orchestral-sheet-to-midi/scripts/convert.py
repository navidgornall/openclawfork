#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "music21>=9.0.0",
# ]
# ///
"""
Convert orchestral sheet music (MusicXML or MuseScore) to per-part MIDI files.

Usage:
    uv run convert.py /path/to/score.xml
    uv run convert.py /path/to/score.mscz --zip --group-strings
"""

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

SUPPORTED_EXTENSIONS = {".xml", ".musicxml", ".mxl", ".mscz"}

STRING_FAMILY_KEYWORDS = {
    "violin", "violino", "viola", "cello", "violoncello",
    "bass", "contrabass", "double bass", "kontrabass",
}


def eprint(msg: str) -> None:
    print(msg, file=sys.stderr)


def default_out_dir() -> Path:
    now = dt.datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    preferred = Path.home() / "Projects" / "tmp"
    base = preferred if preferred.is_dir() else Path("./tmp")
    base.mkdir(parents=True, exist_ok=True)
    return base / f"orchestral-sheet-to-midi-{now}"


def sanitize_name(name: str) -> str:
    name = name.strip()
    name = re.sub(r"\s+", "_", name)
    name = re.sub(r"[^\w\-]", "", name)
    return name or "Part"


def is_string_part(instrument_name: str) -> bool:
    lower = instrument_name.lower()
    return any(kw in lower for kw in STRING_FAMILY_KEYWORDS)


def convert_mscz_to_xml(input_path: Path, tmp_dir: Path) -> Path:
    xml_path = tmp_dir / (input_path.stem + ".musicxml")
    try:
        result = subprocess.run(
            ["mscore", "-o", str(xml_path), str(input_path)],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        eprint("Error: 'mscore' not found on PATH.")
        eprint("Install MuseScore 3 or 4 to convert .mscz files:")
        eprint("  macOS:  brew install --cask musescore")
        eprint("  Then add to PATH: export PATH=\"/Applications/MuseScore 4.app/Contents/MacOS:$PATH\"")
        eprint("  Linux:  see https://musescore.org/en/download")
        sys.exit(1)
    except subprocess.CalledProcessError as exc:
        eprint(f"Error: mscore conversion failed (exit {exc.returncode}).")
        if exc.stderr:
            eprint(exc.stderr.strip())
        sys.exit(1)
    if not xml_path.exists():
        eprint(f"Error: mscore ran but produced no output at {xml_path}")
        sys.exit(1)
    return xml_path


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Convert orchestral sheet music to per-part MIDI files."
    )
    ap.add_argument("input", help="Path to .xml, .musicxml, .mxl, or .mscz score file.")
    ap.add_argument("--out-dir", default="", help="Override output directory.")
    ap.add_argument(
        "--zip",
        action="store_true",
        help="Also produce a ZIP archive of all MIDI files.",
    )
    ap.add_argument(
        "--group-strings",
        action="store_true",
        help="Also produce a combined strings-only MIDI (violin/viola/cello/bass merged).",
    )
    args = ap.parse_args()

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        eprint(f"Error: Input file not found: {input_path}")
        return 1
    if input_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        eprint(f"Error: Unsupported file type '{input_path.suffix}'.")
        eprint(f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
        return 1

    if args.out_dir:
        out_dir = Path(args.out_dir).expanduser().resolve()
    else:
        out_dir = default_out_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {out_dir}")

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)

        if input_path.suffix.lower() == ".mscz":
            print("Converting MuseScore file to MusicXML via mscore...")
            parse_path = convert_mscz_to_xml(input_path, tmp_dir)
        else:
            parse_path = input_path

        try:
            from music21 import converter
            from music21 import stream as m21stream
        except ImportError:
            eprint("Error: music21 not available. Run this script with `uv run` to auto-install.")
            return 1

        print(f"Parsing: {parse_path.name}")
        try:
            score = converter.parse(str(parse_path))
        except Exception as exc:
            eprint(f"Error: Failed to parse score: {exc}")
            return 1

        parts = list(score.parts)
        if not parts:
            eprint("Error: No instrument parts found in score.")
            return 1
        print(f"Found {len(parts)} part(s).")

        manifest: list[dict] = []
        string_parts: list = []
        midi_files: list[Path] = []

        for i, part in enumerate(parts, start=1):
            try:
                instr = part.getInstrument()
                raw_name: str = instr.instrumentName or f"Part_{i}"
            except Exception:
                raw_name = f"Part_{i}"

            safe_name = sanitize_name(raw_name)
            filename = f"{i:02d}-{safe_name}.mid"
            midi_path = out_dir / filename

            try:
                part.write("midi", fp=str(midi_path))
            except Exception as exc:
                eprint(f"Warning: Failed to export part {i} ({raw_name}): {exc}")
                continue

            try:
                gm_program: int | None = part.getInstrument().midiProgram
            except Exception:
                gm_program = None

            label = f"  [{i:02d}] {raw_name} → {filename}"
            if gm_program is not None:
                label += f" (GM #{gm_program})"
            print(label)
            print(f"MEDIA: {midi_path.resolve()}")

            manifest.append({
                "track": i,
                "instrument": raw_name,
                "filename": filename,
                "gm_program": gm_program,
            })
            midi_files.append(midi_path)

            if args.group_strings and is_string_part(raw_name):
                string_parts.append(part)

        if not manifest:
            eprint("Error: No parts were successfully exported.")
            return 1

        if args.group_strings:
            if not string_parts:
                print("Note: --group-strings set but no string parts detected (violin/viola/cello/bass).")
            else:
                print(f"Combining {len(string_parts)} string part(s) into strings.mid...")
                strings_score = m21stream.Score()
                for sp in string_parts:
                    strings_score.append(sp)
                strings_path = out_dir / "strings.mid"
                try:
                    strings_score.write("midi", fp=str(strings_path))
                    manifest.append({
                        "track": None,
                        "instrument": "Strings (combined)",
                        "filename": "strings.mid",
                        "gm_program": None,
                    })
                    midi_files.append(strings_path)
                    print(f"MEDIA: {strings_path.resolve()}")
                except Exception as exc:
                    eprint(f"Warning: Failed to write strings.mid: {exc}")

        manifest_path = out_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps({"source": str(input_path), "parts": manifest}, indent=2),
            encoding="utf-8",
        )
        print(f"Manifest: {manifest_path}")

        if args.zip:
            zip_path = out_dir / "midi-files.zip"
            try:
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    for mf in midi_files:
                        zf.write(mf, mf.name)
                    zf.write(manifest_path, "manifest.json")
                print(f"MEDIA: {zip_path.resolve()}")
            except Exception as exc:
                eprint(f"Warning: Failed to write ZIP: {exc}")

    print(f"\nDone. {len([m for m in manifest if m['track'] is not None])} instrument track(s) exported to: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
