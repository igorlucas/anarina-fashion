"""Prepare Anarina Fashion brand assets from the identity manual PDF."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PDF = Path(r"C:\Users\Igor Silva\Downloads\Manual Identidade Visual - ANARINA FASHION 2026-1.pdf")
RAW = ROOT / "assets" / "_raw"
LOGOS = ROOT / "assets" / "logos"
ELEMENTS = ROOT / "assets" / "elements"
UI = ROOT / "assets" / "ui"

WANTED = {
    1168: ("logos", "logo-primary-c01"),
    1183: ("logos", "logo-c02-boutique"),
    1198: ("logos", "logo-c03-monogram"),
    1213: ("logos", "logo-c04-minimal"),
    1228: ("logos", "logo-c05-monoline"),
    1243: ("logos", "logo-reduced-c06"),
    788: ("elements", "sun"),
    789: ("elements", "water"),
    790: ("elements", "rosette"),
    1572: ("ui", "landing-reference"),
}


def knock_out_black(src: Path, dest: Path, hard: int = 18, soft: int = 42) -> None:
    im = Image.open(src).convert("RGBA")
    pixels = im.load()
    width, height = im.size
    for y in range(height):
        for x in range(width):
            r, g, b, _ = pixels[x, y]
            peak = max(r, g, b)
            if peak <= hard:
                pixels[x, y] = (r, g, b, 0)
            elif peak < soft:
                alpha = int(255 * (peak - hard) / (soft - hard))
                pixels[x, y] = (r, g, b, alpha)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest)


def extract() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    seen: set[int] = set()
    for page in doc:
        for img in page.get_images(full=True):
            xref = img[0]
            if xref not in WANTED or xref in seen:
                continue
            pix = pymupdf.Pixmap(doc, xref)
            if pix.n >= 5:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            folder, name = WANTED[xref]
            raw_path = RAW / f"{name}.png"
            pix.save(raw_path)
            seen.add(xref)
            if folder == "ui":
                UI.mkdir(parents=True, exist_ok=True)
                shutil.copy2(raw_path, UI / f"{name}.png")
            elif folder == "logos":
                print(f"skipped legacy logo extract {name}")
            else:
                knock_out_black(raw_path, ELEMENTS / f"{name}.png")
            print(f"prepared {name}")
    missing = set(WANTED) - seen
    if missing:
        raise SystemExit(f"missing xrefs: {sorted(missing)}")


SUN_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" fill="none">
  <circle cx="120" cy="120" r="16" fill="#C5A15A"/>
  <g stroke="#C5A15A" stroke-width="2.2" stroke-linecap="round">
    <line x1="120" y1="18" x2="120" y2="78"/>
    <line x1="120" y1="162" x2="120" y2="222"/>
    <line x1="18" y1="120" x2="78" y2="120"/>
    <line x1="162" y1="120" x2="222" y2="120"/>
    <line x1="48" y1="48" x2="90" y2="90"/>
    <line x1="150" y1="150" x2="192" y2="192"/>
    <line x1="192" y1="48" x2="150" y2="90"/>
    <line x1="90" y1="150" x2="48" y2="192"/>
    <line x1="78" y1="28" x2="98" y2="82"/>
    <line x1="142" y1="158" x2="162" y2="212"/>
    <line x1="162" y1="28" x2="142" y2="82"/>
    <line x1="98" y1="158" x2="78" y2="212"/>
    <line x1="28" y1="78" x2="82" y2="98"/>
    <line x1="158" y1="142" x2="212" y2="162"/>
    <line x1="28" y1="162" x2="82" y2="142"/>
    <line x1="158" y1="98" x2="212" y2="78"/>
  </g>
</svg>
"""

WATER_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 80" fill="none">
  <path d="M8 22c28-16 52-16 80 0s52 16 80 0 52-16 80 0 44 16 64 8" stroke="#C5A15A" stroke-width="2.4" stroke-linecap="round"/>
  <path d="M8 40c28-16 52-16 80 0s52 16 80 0 52-16 80 0 44 16 64 8" stroke="#1F6F78" stroke-width="2.4" stroke-linecap="round"/>
  <path d="M8 58c28-16 52-16 80 0s52 16 80 0 52-16 80 0 44 16 64 8" stroke="#C5A15A" stroke-width="2.4" stroke-linecap="round"/>
</svg>
"""

ROSETTE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" fill="none">
  <g stroke="#C5A15A" stroke-width="2.4">
    <circle cx="100" cy="100" r="18"/>
    <ellipse cx="100" cy="58" rx="16" ry="28"/>
    <ellipse cx="100" cy="142" rx="16" ry="28"/>
    <ellipse cx="58" cy="100" rx="28" ry="16"/>
    <ellipse cx="142" cy="100" rx="28" ry="16"/>
    <ellipse cx="70" cy="70" rx="16" ry="28" transform="rotate(-45 70 70)"/>
    <ellipse cx="130" cy="70" rx="16" ry="28" transform="rotate(45 130 70)"/>
    <ellipse cx="70" cy="130" rx="16" ry="28" transform="rotate(45 70 130)"/>
    <ellipse cx="130" cy="130" rx="16" ry="28" transform="rotate(-45 130 130)"/>
  </g>
</svg>
"""

FLAME_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 120" fill="none">
  <path d="M40 8c8 18 22 28 22 50 0 20-10 34-22 42-12-8-22-22-22-42 0-22 14-32 22-50Z" stroke="#C5A15A" stroke-width="2.4" fill="none"/>
  <path d="M40 42c4 8 10 12 10 22 0 10-4 16-10 20-6-4-10-10-10-20 0-10 6-14 10-22Z" fill="#D8A33D"/>
</svg>
"""


def write_vectors() -> None:
    ELEMENTS.mkdir(parents=True, exist_ok=True)
    (ELEMENTS / "sun.svg").write_text(SUN_SVG, encoding="utf-8")
    (ELEMENTS / "water.svg").write_text(WATER_SVG, encoding="utf-8")
    (ELEMENTS / "rosette.svg").write_text(ROSETTE_SVG, encoding="utf-8")
    (ELEMENTS / "flame.svg").write_text(FLAME_SVG, encoding="utf-8")


TOKENS = {
    "brand": "ANARINA FASHION",
    "year": 2026,
    "logo": {
        "primary": "Concept 01 - Water, Sun and Fire",
        "reduced": "Concept 06 - Water and Light Monoline",
        "submark": "Concept 04 - Minimal Premium",
    },
    "color": {
        "deep-black": {"value": "#0E0D0B", "role": "typography, dark surfaces"},
        "champagne-gold": {"value": "#C5A15A", "role": "premium signature"},
        "old-gold": {"value": "#8F6D32", "role": "gold hover and depth"},
        "ivory-silk": {"value": "#F8F5EE", "role": "page background"},
        "persian-turquoise": {"value": "#1F6F78", "role": "campaign support"},
        "saffron-light": {"value": "#D8A33D", "role": "light and accent"},
        "stage-burgundy": {"value": "#541E2A", "role": "stage content"},
        "midnight-blue": {"value": "#0D1A26", "role": "stage content"},
        "soft-sand": {"value": "#D7C7AA", "role": "dividers and quiet fills"},
    },
    "typography": {
        "display": "Cormorant Garamond",
        "wordmark": "Cinzel",
        "ui": "Inter",
    },
}


def write_tokens() -> None:
    (ROOT / "assets" / "tokens.json").write_text(
        json.dumps(TOKENS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    extract()
    write_vectors()
    write_tokens()
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "extract_pdf_logos", Path(__file__).with_name("extract-pdf-logos.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main()
    print("done")
