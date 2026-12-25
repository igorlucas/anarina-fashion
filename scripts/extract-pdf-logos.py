"""Extract the exact ANARINA FASHION logos from the identity manual PDF."""

from __future__ import annotations

from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PDF = Path(r"C:\Users\Igor Silva\Downloads\Manual Identidade Visual - ANARINA FASHION 2026-1.pdf")
LOGOS = ROOT / "assets" / "logos"
NATIVE = LOGOS / "native"
RAW = ROOT / "assets" / "_raw"

# page index, xref, output stem. Cover placement is the largest C01 instance.
LOGO_JOBS = (
    (0, 1039, "logo-primary-c01"),
    (5, 1183, "logo-c02-boutique"),
    (6, 1198, "logo-c03-monogram"),
    (7, 1213, "logo-c04-minimal"),
    (8, 1228, "logo-c05-monoline"),
    (9, 1243, "logo-reduced-c06"),
)

RENDER_ZOOM = 8
IVORY = (248, 245, 238, 255)
ON_DARK = (248, 245, 238)


def extract_native(doc: pymupdf.Document, xref: int) -> Image.Image:
    info = doc.extract_image(xref)
    pix = pymupdf.Pixmap(doc, xref)
    if pix.n >= 5 and pix.alpha == 0:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    smask = info.get("smask") or 0
    if smask:
        pix = pymupdf.Pixmap(pix, pymupdf.Pixmap(doc, smask))
    return Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)


def render_logo(doc: pymupdf.Document, page_index: int, xref: int) -> Image.Image:
    page = doc[page_index]
    bbox = None
    for info in page.get_image_info(xrefs=True):
        if info.get("xref") == xref:
            bbox = pymupdf.Rect(info["bbox"])
            break
    if bbox is None:
        raise SystemExit(f"logo xref {xref} not placed on page {page_index + 1}")
    pix = page.get_pixmap(matrix=pymupdf.Matrix(RENDER_ZOOM, RENDER_ZOOM), clip=bbox, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def sample_background(im: Image.Image) -> tuple[int, int, int]:
    rgb = im.convert("RGB")
    w, h = rgb.size
    samples = [
        rgb.getpixel((2, 2)),
        rgb.getpixel((w - 3, 2)),
        rgb.getpixel((2, h - 3)),
        rgb.getpixel((w - 3, h - 3)),
        rgb.getpixel((w // 2, 2)),
        rgb.getpixel((2, h // 2)),
    ]
    channels = list(zip(*samples))
    return tuple(sorted(channel)[len(channel) // 2] for channel in channels)


def knock_out_background(im: Image.Image, hard: int = 16, soft: int = 42) -> Image.Image:
    rgb = im.convert("RGB")
    bg = sample_background(rgb)
    out = Image.new("RGBA", rgb.size)
    src = rgb.load()
    dest = out.load()
    br, bgc, bb = bg
    width, height = rgb.size
    for y in range(height):
        for x in range(width):
            r, g, b = src[x, y]
            dist = max(abs(r - br), abs(g - bgc), abs(b - bb))
            if dist <= hard:
                dest[x, y] = (r, g, b, 0)
                continue
            if dist >= soft:
                dest[x, y] = (r, g, b, 255)
                continue
            alpha = int(round(255 * (dist - hard) / (soft - hard)))
            a = alpha / 255
            fr = int(round((r - br * (1 - a)) / a))
            fg = int(round((g - bgc * (1 - a)) / a))
            fb = int(round((b - bb * (1 - a)) / a))
            dest[x, y] = (
                min(255, max(0, fr)),
                min(255, max(0, fg)),
                min(255, max(0, fb)),
                alpha,
            )
    return trim(out)


def trim(im: Image.Image, pad: int = 24) -> Image.Image:
    alpha = im.getchannel("A")
    bbox = alpha.getbbox()
    if bbox is None:
        return im
    left, top, right, bottom = bbox
    left = max(0, left - pad)
    top = max(0, top - pad)
    right = min(im.width, right + pad)
    bottom = min(im.height, bottom + pad)
    return im.crop((left, top, right, bottom))


def is_gold(r: int, g: int, b: int) -> bool:
    return r >= 120 and r > g >= b - 8 and (r - b) >= 36 and g >= 70


def to_on_dark(im: Image.Image) -> Image.Image:
    src = im.convert("RGBA")
    out = Image.new("RGBA", src.size)
    pixels_in = src.load()
    pixels_out = out.load()
    width, height = src.size
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels_in[x, y]
            if a == 0:
                pixels_out[x, y] = (0, 0, 0, 0)
                continue
            if is_gold(r, g, b):
                pixels_out[x, y] = (r, g, b, a)
                continue
            pixels_out[x, y] = (*ON_DARK, a)
    return out


def save_preview(im: Image.Image, dest: Path, background: tuple[int, int, int, int]) -> None:
    canvas = Image.new("RGBA", im.size, background)
    canvas.alpha_composite(im.convert("RGBA"))
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(dest)


def main() -> None:
    LOGOS.mkdir(parents=True, exist_ok=True)
    NATIVE.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    preview = ROOT / "assets" / "_preview-logos"
    preview.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(PDF)
    for page_index, xref, stem in LOGO_JOBS:
        native = extract_native(doc, xref)
        native_path = NATIVE / f"{stem}.png"
        native.save(native_path)
        native.save(RAW / f"{stem}.png")

        rendered = render_logo(doc, page_index, xref)
        highres = knock_out_background(rendered)
        highres_path = LOGOS / f"{stem}.png"
        highres.save(highres_path)

        on_dark = to_on_dark(highres)
        on_dark_path = LOGOS / f"{stem}-on-dark.png"
        on_dark.save(on_dark_path)

        save_preview(highres, preview / f"{stem}-on-ivory.png", IVORY)
        save_preview(on_dark, preview / f"{stem}-on-black.png", (14, 13, 11, 255))
        print(
            f"{stem}: native {native.size[0]}x{native.size[1]} "
            f"highres {highres.size[0]}x{highres.size[1]}"
        )

    # Light-background aliases kept for existing brand-board filenames.
    Image.open(LOGOS / "logo-reduced-c06.png").save(LOGOS / "logo-reduced-c06-dark.png")
    Image.open(LOGOS / "logo-c05-monoline.png").save(LOGOS / "logo-c05-monoline-dark.png")
    print("done")


if __name__ == "__main__":
    main()
