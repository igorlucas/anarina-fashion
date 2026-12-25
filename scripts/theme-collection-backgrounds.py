"""Replace light studio backgrounds with the landing page dark theme."""

from __future__ import annotations

import shutil
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
COLLECTIONS = ROOT / "dev-assets" / "photography" / "collections"
ORIGINALS = ROOT / "dev-assets" / "photography" / "collections-original"
PREVIEW = ROOT / "dev-assets" / "photography" / "_theme-preview"

THEME_BASE = (14, 13, 11)
THEME_MID = (13, 26, 38)
THEME_GLOW = (42, 34, 24)
MARKER = (255, 0, 255)

LIGHT_STUDIO = {
    "latina/latina-02.png",
    "latina/latina-03.jpg",
    "orientais/oriental-03.png",
    "orientais/oriental-04.png",
    "orientais/oriental-05.png",
    "orientais/oriental-06.png",
    "orientais/oriental-07.png",
    "orientais/oriental-08.png",
    "orientais/oriental-09.png",
    "orientais/oriental-10.png",
    "orientais/oriental-11.png",
    "orientais/oriental-12.png",
}

LIFESTYLE = {
    "latina/latina-01.png",
}


def rel_key(path: Path) -> str:
    return path.relative_to(COLLECTIONS).as_posix()


def backup_originals() -> None:
    for photo in COLLECTIONS.rglob("*"):
        if photo.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            continue
        dest = ORIGINALS / photo.relative_to(COLLECTIONS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copy2(photo, dest)


def corner_color(im: Image.Image) -> tuple[int, int, int]:
    rgb = im.convert("RGB")
    w, h = rgb.size
    samples = [
        rgb.getpixel((2, 2)),
        rgb.getpixel((w - 3, 2)),
        rgb.getpixel((2, h - 3)),
        rgb.getpixel((w - 3, h - 3)),
        rgb.getpixel((8, 8)),
        rgb.getpixel((w - 9, 8)),
        rgb.getpixel((8, h - 9)),
        rgb.getpixel((w - 9, h - 9)),
    ]
    return tuple(sum(px[i] for px in samples) // len(samples) for i in range(3))


def color_distance(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def flood_background(im: Image.Image, bg: tuple[int, int, int], thresh: int) -> Image.Image:
    marked = im.convert("RGB").copy()
    w, h = marked.size
    seeds = [
        (1, 1),
        (w - 2, 1),
        (1, h - 2),
        (w - 2, h - 2),
        (w // 2, 1),
        (w // 2, h - 2),
        (1, h // 2),
        (w - 2, h // 2),
        (w // 2, 8),
        (w // 4, 1),
        ((3 * w) // 4, 1),
    ]
    for seed in seeds:
        pixel = marked.getpixel(seed)
        if pixel == MARKER:
            continue
        if color_distance(pixel, bg) <= thresh * 3:
            ImageDraw.floodfill(marked, seed, MARKER, thresh=thresh)
    return marked


def absorb_background_holes(marked: Image.Image, source: Image.Image, bg: tuple[int, int, int], thresh: int) -> Image.Image:
    """Grow the studio mask into connected leftover background, including fringe gaps."""
    rgb = source.convert("RGB")
    w, h = marked.size
    pixels = marked.load()
    src = rgb.load()
    limit = thresh * 3
    queue: deque[tuple[int, int]] = deque()
    for y in range(h):
        for x in range(w):
            if pixels[x, y] == MARKER:
                queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if nx < 0 or ny < 0 or nx >= w or ny >= h:
                continue
            if pixels[nx, ny] == MARKER:
                continue
            if color_distance(src[nx, ny], bg) <= limit:
                pixels[nx, ny] = MARKER
                queue.append((nx, ny))
    # Paired studio shots can keep a bright vertical seam between the two views.
    bright_cols = []
    for x in range(w):
        bright = 0
        top_bright = False
        bottom_bright = False
        for y in range(h):
            r, g, b = src[x, y]
            is_bright = min(r, g, b) >= 200 and max(r, g, b) - min(r, g, b) <= 28
            if is_bright:
                bright += 1
                if y < 12:
                    top_bright = True
                if y > h - 13:
                    bottom_bright = True
        if bright > h * 0.9 and top_bright and bottom_bright:
            bright_cols.append(x)
    run: list[int] = []
    runs: list[list[int]] = []
    for x in bright_cols:
        if run and x == run[-1] + 1:
            run.append(x)
        else:
            if run:
                runs.append(run)
            run = [x]
    if run:
        runs.append(run)
    for seam in runs:
        if 1 <= len(seam) <= 8 and seam[0] > 8 and seam[-1] < w - 9:
            for x in seam:
                for y in range(h):
                    pixels[x, y] = MARKER
    return marked


def chroma(pixel: tuple[int, int, int]) -> int:
    return max(pixel) - min(pixel)


def remove_studio_islands(marked: Image.Image, source: Image.Image, bg: tuple[int, int, int], thresh: int) -> Image.Image:
    """Clear enclosed studio gaps, such as the white space between arms and torso."""
    rgb = source.convert("RGB")
    w, h = marked.size
    pixels = marked.load()
    src = rgb.load()
    limit = thresh * 3
    seen = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if seen[y][x] or pixels[x, y] == MARKER:
                continue
            pixel = src[x, y]
            if color_distance(pixel, bg) > limit or chroma(pixel) > 26:
                continue
            stack = [(x, y)]
            seen[y][x] = True
            component: list[tuple[int, int]] = []
            while stack:
                cx, cy = stack.pop()
                component.append((cx, cy))
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if nx < 0 or ny < 0 or nx >= w or ny >= h or seen[ny][nx]:
                        continue
                    if pixels[nx, ny] == MARKER:
                        continue
                    neighbor = src[nx, ny]
                    if color_distance(neighbor, bg) <= limit and chroma(neighbor) <= 26:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            if len(component) >= 70:
                for cx, cy in component:
                    pixels[cx, cy] = MARKER
    return marked


def build_alpha(marked: Image.Image, source: Image.Image, bg: tuple[int, int, int], thresh: int) -> Image.Image:
    w, h = marked.size
    alpha = Image.new("L", (w, h), 255)
    marked_px = marked.load()
    src = source.convert("RGB").load()
    alpha_px = alpha.load()
    soft = max(18, thresh)
    for y in range(h):
        for x in range(w):
            if marked_px[x, y] == MARKER:
                alpha_px[x, y] = 0
                continue
            dist = color_distance(src[x, y], bg)
            if dist < soft * 3:
                # Keep costume pixels, but fade studio fringe.
                edge = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and marked_px[nx, ny] == MARKER:
                        edge = True
                        break
                if edge:
                    alpha_px[x, y] = max(0, min(255, int(255 * dist / (soft * 3))))
    return alpha.filter(ImageFilter.GaussianBlur(radius=0.6))


def unblend_white_matte(source: Image.Image, alpha: Image.Image, bg: tuple[int, int, int]) -> Image.Image:
    rgb = source.convert("RGB")
    out = Image.new("RGBA", rgb.size)
    src = rgb.load()
    alp = alpha.load()
    dst = out.load()
    w, h = rgb.size
    for y in range(h):
        for x in range(w):
            a = alp[x, y]
            r, g, b = src[x, y]
            if a <= 0:
                dst[x, y] = (0, 0, 0, 0)
                continue
            if a >= 250:
                dst[x, y] = (r, g, b, 255)
                continue
            af = a / 255
            nr = int(max(0, min(255, (r - (1 - af) * bg[0]) / af)))
            ng = int(max(0, min(255, (g - (1 - af) * bg[1]) / af)))
            nb = int(max(0, min(255, (b - (1 - af) * bg[2]) / af)))
            dst[x, y] = (nr, ng, nb, a)
    return out


def themed_canvas(size: tuple[int, int]) -> Image.Image:
    w, h = size
    canvas = Image.new("RGB", size, THEME_BASE)
    glow = Image.new("RGB", size, THEME_BASE)
    draw = ImageDraw.Draw(glow)
    cx, cy = w // 2, int(h * 0.42)
    max_r = int(max(w, h) * 0.72)
    for i in range(18, 0, -1):
        t = i / 18
        radius_x = int(max_r * t)
        radius_y = int(max_r * 1.15 * t)
        color = tuple(
            int(THEME_BASE[c] + (THEME_GLOW[c] - THEME_BASE[c]) * (1 - t) * 0.9
                + (THEME_MID[c] - THEME_BASE[c]) * (1 - t) * 0.25)
            for c in range(3)
        )
        draw.ellipse((cx - radius_x, cy - radius_y, cx + radius_x, cy + radius_y), fill=color)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(18, w // 28)))
    return Image.blend(canvas, glow, 0.92)


def composite_subject(cutout: Image.Image) -> Image.Image:
    bg = themed_canvas(cutout.size).convert("RGBA")
    return scrub_light_fringe(Image.alpha_composite(bg, cutout).convert("RGB"))


def scrub_light_fringe(im: Image.Image) -> Image.Image:
    """Remove pale studio outlines that still touch the dark theme background."""
    rgb = im.convert("RGB")
    w, h = rgb.size
    src = rgb.load()
    out = rgb.copy()
    dst = out.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            pixel = src[x, y]
            if max(pixel) < 168:
                continue
            neighbors = [
                src[x - 1, y], src[x + 1, y], src[x, y - 1], src[x, y + 1],
                src[x - 1, y - 1], src[x + 1, y - 1], src[x - 1, y + 1], src[x + 1, y + 1],
            ]
            touches_bg = any(max(n) < 48 for n in neighbors)
            if not touches_bg:
                continue
            lum = sum(pixel) / 3
            darker_subject = any(max(n) >= 48 and (sum(n) / 3) < lum - 48 for n in neighbors)
            if darker_subject and (chroma(pixel) <= 70 or min(pixel) >= 150):
                dst[x, y] = src[x - 1, y] if max(src[x - 1, y]) < 48 else (18, 16, 14)
    return out


def theme_studio(path: Path) -> Image.Image:
    source = Image.open(path).convert("RGB")
    bg = corner_color(source)
    thresh = 28 if min(bg) > 235 else 36
    marked = flood_background(source, bg, thresh)
    marked = absorb_background_holes(marked, source, bg, thresh)
    marked = remove_studio_islands(marked, source, bg, thresh)
    alpha = build_alpha(marked, source, bg, thresh)
    alpha = defringe_alpha(alpha, source, bg)
    alpha = defringe_alpha(alpha, source, bg)
    cutout = unblend_white_matte(source, alpha, bg)
    return composite_subject(cutout)


def defringe_alpha(alpha: Image.Image, source: Image.Image, bg: tuple[int, int, int]) -> Image.Image:
    """Drop leftover white studio fringe around dark fabric."""
    rgb = source.convert("RGB")
    w, h = rgb.size
    src = rgb.load()
    alp = alpha.load()
    cleaned = alpha.copy()
    out = cleaned.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if alp[x, y] == 0:
                continue
            near_bg = (
                alp[x - 1, y] == 0
                or alp[x + 1, y] == 0
                or alp[x, y - 1] == 0
                or alp[x, y + 1] == 0
            )
            if not near_bg:
                continue
            pixel = src[x, y]
            if min(pixel) >= 168 and chroma(pixel) <= 55:
                fade = max(0, 255 - (min(pixel) - 130) * 3)
                out[x, y] = min(alp[x, y], fade)
            elif color_distance(pixel, bg) < 110:
                out[x, y] = min(alp[x, y], 70)
            else:
                neighbors = [src[x - 1, y], src[x + 1, y], src[x, y - 1], src[x, y + 1]]
                darker = [sum(n) / 3 for n in neighbors if alp[x, y] and sum(n) / 3 < sum(pixel) / 3 - 35]
                if darker and min(pixel) >= 150:
                    out[x, y] = min(alp[x, y], 80)
    return cleaned.filter(ImageFilter.GaussianBlur(radius=0.45))


def theme_lifestyle(path: Path) -> Image.Image:
    source = Image.open(path).convert("RGB")
    w, h = source.size
    vignette = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(vignette)
    draw.ellipse((-int(w * 0.08), -int(h * 0.06), int(w * 1.08), int(h * 1.08)), fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(radius=max(40, w // 10)))
    dark = Image.new("RGB", (w, h), THEME_BASE)
    # Keep the scene, but settle the edges into the page black.
    faded = Image.composite(source, dark, vignette)
    graded = Image.blend(faded, dark, 0.12)
    return Image.blend(source, graded, 0.72)


def save_photo(im: Image.Image, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.suffix.lower() in {".jpg", ".jpeg"}:
        im.save(dest, quality=92, optimize=True)
    else:
        im.save(dest, optimize=True)


def process(preview_only: bool = False) -> None:
    backup_originals()
    targets = []
    for photo in sorted(ORIGINALS.rglob("*")):
        if photo.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            continue
        key = photo.relative_to(ORIGINALS).as_posix()
        if key in LIGHT_STUDIO or key in LIFESTYLE:
            targets.append((key, photo))

    out_root = PREVIEW if preview_only else COLLECTIONS
    for key, original in targets:
        print(f"theme {key}")
        if key in LIFESTYLE:
            result = theme_lifestyle(original)
        else:
            result = theme_studio(original)
        save_photo(result, out_root / key)
        print(f"  wrote {(out_root / key).relative_to(ROOT)}")


if __name__ == "__main__":
    import sys

    process(preview_only="--preview" in sys.argv)
