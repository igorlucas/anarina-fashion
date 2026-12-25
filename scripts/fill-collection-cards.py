"""Place complete collection photos on the card canvas without cropping the design."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
COLLECTIONS = ROOT / "dev-assets" / "photography" / "collections"
ORIGINALS = ROOT / "dev-assets" / "photography" / "collections-original"
PREVIEW = ROOT / "dev-assets" / "photography" / "_fill-preview"

CARD_BG = (14, 13, 11)
CARD_RATIO = 3 / 4
MIN_HEIGHT = 1600
FILL = 0.90

FULL_BLEED = {
    "latina/latina-01.png",
    "orientais/oriental-01.png",
    "orientais/oriental-02.png",
}


def load_theme():
    spec = importlib.util.spec_from_file_location(
        "theme_collection_backgrounds",
        ROOT / "scripts" / "theme-collection-backgrounds.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def card_size(subject_w: int, subject_h: int) -> tuple[int, int]:
    need_h = subject_h / FILL
    need_w = subject_w / FILL
    height = max(need_h, need_w / CARD_RATIO, MIN_HEIGHT)
    width = height * CARD_RATIO
    return int(round(width)), int(round(height))


def is_studio_white(pixel: tuple[int, int, int], bg: tuple[int, int, int]) -> bool:
    distance = abs(pixel[0] - bg[0]) + abs(pixel[1] - bg[1]) + abs(pixel[2] - bg[2])
    chroma = max(pixel) - min(pixel)
    return distance <= 78 or (min(pixel) >= 188 and chroma <= 36)


def clean_alpha(alpha: Image.Image, source: Image.Image, bg: tuple[int, int, int]) -> Image.Image:
    """Remove white studio fringe without eating the costume edge."""
    rgb = source.convert("RGB")
    w, h = rgb.size
    src = rgb.load()
    cleaned = alpha.copy()
    out = cleaned.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if out[x, y] == 0:
                continue
            near_bg = (
                out[x - 1, y] < 24
                or out[x + 1, y] < 24
                or out[x, y - 1] < 24
                or out[x, y + 1] < 24
            )
            if not near_bg:
                continue
            pixel = src[x, y]
            if is_studio_white(pixel, bg):
                out[x, y] = 0
                continue
            # Mixed edge pixels keep costume color only when they are clearly not the old white backdrop.
            if min(pixel) >= 150 and (max(pixel) - min(pixel)) <= 48:
                out[x, y] = 0
    return cleaned


def subject_cutout(theme, original: Image.Image) -> Image.Image:
    source = original.convert("RGB")
    bg = theme.corner_color(source)
    thresh = 26 if min(bg) > 235 else 34
    marked = theme.flood_background(source, bg, thresh)
    marked = theme.absorb_background_holes(marked, source, bg, thresh)
    marked = theme.remove_studio_islands(marked, source, bg, thresh)
    alpha = theme.build_alpha(marked, source, bg, thresh)
    alpha = clean_alpha(alpha, source, bg)
    alpha = clean_alpha(alpha, source, bg)
    alpha = alpha.filter(ImageFilter.GaussianBlur(radius=0.35))
    alpha = clean_alpha(alpha, source, bg)
    cutout = theme.unblend_white_matte(source, alpha, bg)
    # After unblend, drop any remaining pale edge that still reads as the old backdrop.
    rgba = cutout.load()
    alp = alpha.load()
    w, h = source.size
    src = source.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if alp[x, y] == 0:
                continue
            near_bg = alp[x - 1, y] < 20 or alp[x + 1, y] < 20 or alp[x, y - 1] < 20 or alp[x, y + 1] < 20
            if near_bg and is_studio_white(src[x, y], bg):
                rgba[x, y] = (0, 0, 0, 0)
    return cutout


def bbox_from_cutout(cutout: Image.Image, margin_ratio: float = 0.045) -> tuple[int, int, int, int]:
    alpha = cutout.getchannel("A").point(lambda value: 255 if value > 16 else 0)
    box = alpha.getbbox()
    if not box:
        return (0, 0, cutout.width, cutout.height)
    left, top, right, bottom = box
    pad_x = max(12, int((right - left) * margin_ratio))
    pad_y = max(12, int((bottom - top) * margin_ratio))
    return (
        max(0, left - pad_x),
        max(0, top - pad_y),
        min(cutout.width, right + pad_x),
        min(cutout.height, bottom + pad_y),
    )


def recolor_pale_fringe(im: Image.Image, passes: int = 3) -> Image.Image:
    """Replace leftover white studio rim with the nearby fabric color."""
    rgb = im.convert("RGB")
    w, h = rgb.size

    def lum(pixel: tuple[int, int, int]) -> float:
        return (pixel[0] + pixel[1] + pixel[2]) / 3

    def is_bg(pixel: tuple[int, int, int]) -> bool:
        return max(pixel) < 36

    for _ in range(passes):
        src = rgb.load()
        out = rgb.copy()
        dst = out.load()
        for y in range(2, h - 2):
            for x in range(2, w - 2):
                pixel = src[x, y]
                if is_bg(pixel):
                    continue
                neighbors = [
                    (x + dx, y + dy)
                    for dx in (-1, 0, 1)
                    for dy in (-1, 0, 1)
                    if not (dx == 0 and dy == 0)
                ]
                if not any(is_bg(src[nx, ny]) for nx, ny in neighbors):
                    continue
                chroma = max(pixel) - min(pixel)
                if chroma > 42:
                    continue
                inward = [
                    src[nx, ny]
                    for nx, ny in neighbors
                    if (not is_bg(src[nx, ny])) and lum(src[nx, ny]) + 8 < lum(pixel)
                ]
                if lum(pixel) >= 72 and not inward:
                    dst[x, y] = CARD_BG
                elif lum(pixel) >= 38 and inward:
                    inward.sort(key=lum)
                    dst[x, y] = inward[0]
        rgb = out
    return rgb


def fill_product(theme, original_path: Path) -> Image.Image:
    original = Image.open(original_path).convert("RGB")
    cutout = subject_cutout(theme, original)
    box = bbox_from_cutout(cutout)
    subject = cutout.crop(box)
    canvas_w, canvas_h = card_size(subject.width, subject.height)
    scale = min((canvas_w * FILL) / subject.width, (canvas_h * FILL) / subject.height)
    new_size = (
        max(1, int(round(subject.width * scale))),
        max(1, int(round(subject.height * scale))),
    )
    subject = subject.resize(new_size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (canvas_w, canvas_h), CARD_BG + (255,))
    x = (canvas_w - new_size[0]) // 2
    y = (canvas_h - new_size[1]) // 2
    canvas.alpha_composite(subject, (x, y))
    return recolor_pale_fringe(canvas.convert("RGB"))


def fill_full_bleed(path: Path) -> Image.Image:
    source = Image.open(path).convert("RGB")
    canvas_h = max(MIN_HEIGHT, source.height)
    canvas_w = int(round(canvas_h * CARD_RATIO))
    source_ratio = source.width / source.height
    canvas = Image.new("RGB", (canvas_w, canvas_h), CARD_BG)
    if abs(source_ratio - CARD_RATIO) < 0.02:
        filled = source.resize((canvas_w, canvas_h), Image.Resampling.LANCZOS)
        canvas.paste(filled, (0, 0))
        return canvas
    # Keep the whole scene. Fit the photo and extend the side background so the card stays filled.
    scale = canvas_h / source.height
    new_w = max(1, int(round(source.width * scale)))
    new_h = canvas_h
    if new_w > canvas_w:
        scale = canvas_w / source.width
        new_w = canvas_w
        new_h = max(1, int(round(source.height * scale)))
    resized = source.resize((new_w, new_h), Image.Resampling.LANCZOS)
    x = (canvas_w - new_w) // 2
    y = (canvas_h - new_h) // 2
    if x > 0:
        left = resized.crop((0, 0, 1, new_h)).resize((x, new_h))
        right_w = canvas_w - x - new_w
        right = resized.crop((new_w - 1, 0, new_w, new_h)).resize((max(1, right_w), new_h))
        canvas.paste(left, (0, y))
        canvas.paste(right, (x + new_w, y))
    canvas.paste(resized, (x, y))
    return canvas


def save_photo(im: Image.Image, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.suffix.lower() in {".jpg", ".jpeg"}:
        im.save(dest, quality=93, optimize=True)
    else:
        im.save(dest, optimize=True)


def process(preview_only: bool = False) -> None:
    theme = load_theme()
    out_root = PREVIEW if preview_only else COLLECTIONS
    for original in sorted(ORIGINALS.rglob("*")):
        if original.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            continue
        key = original.relative_to(ORIGINALS).as_posix()
        print(f"fill {key}")
        if key in FULL_BLEED:
            result = fill_full_bleed(original)
        else:
            result = fill_product(theme, original)
        dest = out_root / key
        save_photo(result, dest)
        print(f"  {result.size} -> {dest.relative_to(ROOT)}")


if __name__ == "__main__":
    import sys

    process(preview_only="--preview" in sys.argv)
