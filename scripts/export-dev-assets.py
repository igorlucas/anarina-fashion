"""Export developer-ready Anarina Fashion assets from the brand kit."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
DEV = ROOT / "dev-assets"
PDF = Path(r"C:\Users\Igor Silva\Downloads\Manual Identidade Visual - ANARINA FASHION 2026-1.pdf")

LOGO_SOURCES = {
    "logo-primary": ASSETS / "logos" / "logo-primary-c01.png",
    "logo-primary-on-dark": ASSETS / "logos" / "logo-primary-c01-on-dark.png",
    "logo-reduced-on-light": ASSETS / "logos" / "logo-reduced-c06.png",
    "logo-reduced-on-dark": ASSETS / "logos" / "logo-reduced-c06-on-dark.png",
    "logo-submark": ASSETS / "logos" / "logo-c04-minimal.png",
    "logo-submark-on-dark": ASSETS / "logos" / "logo-c04-minimal-on-dark.png",
    "logo-c02-boutique": ASSETS / "logos" / "logo-c02-boutique.png",
    "logo-c03-monogram": ASSETS / "logos" / "logo-c03-monogram.png",
    "logo-c05-monoline": ASSETS / "logos" / "logo-c05-monoline.png",
}

NATIVE_LOGOS = {
    "logo-primary-native": ASSETS / "logos" / "native" / "logo-primary-c01.png",
    "logo-reduced-native": ASSETS / "logos" / "native" / "logo-reduced-c06.png",
    "logo-submark-native": ASSETS / "logos" / "native" / "logo-c04-minimal.png",
}

ICON_SIZES = (24, 32, 48, 64, 128)
FIGURE_WIDTHS = (256, 512, 1024)
FAVICON_SIZES = (16, 32, 48, 180, 192, 512)


def render_svg(svg_path: Path, dest: Path, width: int) -> None:
    doc = pymupdf.open(svg_path)
    page = doc[0]
    scale = width / page.rect.width
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    pix.save(dest)


def export_logos() -> list[dict]:
    records = []
    out = DEV / "logos" / "png"
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob("*"):
        if stale.is_file():
            stale.unlink()
    for name, src in LOGO_SOURCES.items():
        im = Image.open(src).convert("RGBA")
        dest = out / f"{name}.png"
        im.save(dest)
        records.append(
            {
                "file": str(dest.relative_to(DEV)),
                "size": im.size,
                "note": "exact PDF logo, high-resolution page render with transparent background",
            }
        )
    native_dir = out / "native"
    native_dir.mkdir(parents=True, exist_ok=True)
    for stale in native_dir.glob("*"):
        if stale.is_file():
            stale.unlink()
    for name, src in NATIVE_LOGOS.items():
        im = Image.open(src).convert("RGBA")
        dest = native_dir / f"{name}.png"
        im.save(dest)
        records.append(
            {
                "file": str(dest.relative_to(DEV)),
                "size": im.size,
                "note": "native PDF image with soft mask applied",
            }
        )
    return records


def export_favicons() -> list[dict]:
    records = []
    src = Image.open(LOGO_SOURCES["logo-reduced-on-light"]).convert("RGBA")
    out = DEV / "logos" / "favicon"
    out.mkdir(parents=True, exist_ok=True)
    for size in FAVICON_SIZES:
        canvas = Image.new("RGBA", (size, size), (248, 245, 238, 255))
        fitted = src.copy()
        fitted.thumbnail((int(size * 0.86), int(size * 0.86)), Image.Resampling.LANCZOS)
        x = (size - fitted.width) // 2
        y = (size - fitted.height) // 2
        canvas.paste(fitted, (x, y), fitted)
        dest = out / f"favicon-{size}.png"
        canvas.save(dest)
        records.append({"file": str(dest.relative_to(DEV)), "size": (size, size)})
    ico = out / "favicon.ico"
    Image.open(out / "favicon-32.png").save(ico, sizes=[(16, 16), (32, 32), (48, 48)])
    records.append({"file": str(ico.relative_to(DEV)), "size": (32, 32)})
    return records


def export_vectors() -> list[dict]:
    records = []
    for folder, sizes, key in (
        (DEV / "icons" / "svg", ICON_SIZES, "width"),
        (DEV / "figures" / "svg", FIGURE_WIDTHS, "width"),
    ):
        png_root = folder.parent / "png"
        for svg in sorted(folder.glob("*.svg")):
            for size in sizes:
                dest = png_root / f"{size}" / f"{svg.stem}.png"
                render_svg(svg, dest, size)
                records.append({"file": str(dest.relative_to(DEV)), "size": size, "source": svg.name})
    return records


def export_photography() -> list[dict]:
    records = []
    out = DEV / "photography" / "reference"
    out.mkdir(parents=True, exist_ok=True)
    landing = Image.open(ASSETS / "ui" / "landing-reference.png")
    hero = landing.crop((1280, 340, 2070, 1000))
    hero_path = out / "hero-dancer-reference.png"
    hero.save(hero_path)
    records.append(
        {
            "file": str(hero_path.relative_to(DEV)),
            "size": hero.size,
            "note": "cropped from landing mockup; replace with original brand photography",
        }
    )

    collections = DEV / "photography" / "collections"
    if collections.exists():
        for photo in sorted(collections.rglob("*")):
            if photo.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
                continue
            im = Image.open(photo)
            records.append(
                {
                    "file": str(photo.relative_to(DEV)),
                    "size": im.size,
                    "note": "collection photography supplied for the landing",
                }
            )
    return records


def copy_tokens() -> None:
    shutil.copy2(ASSETS / "tokens.json", DEV / "tokens" / "tokens.json")


def main() -> None:
    manifest = {
        "logos": export_logos(),
        "favicons": export_favicons(),
        "vectors": export_vectors(),
        "photography": export_photography(),
    }
    copy_tokens()
    (DEV / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("exported", sum(len(v) for v in manifest.values()), "files")


if __name__ == "__main__":
    main()
