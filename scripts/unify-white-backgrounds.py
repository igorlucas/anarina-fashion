"""Bring every studio backdrop to pure white so photos blend into the #ffffff cards.

No cutout is made. A levels curve is applied only to the backdrop. It leaves tones
at FLOOR untouched and reaches white at CLIP, so there is no visible seam around
the costume and soft floor shadows stay.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

PHOTOS = Path(__file__).resolve().parents[1] / "dev-assets" / "photography"
ORIGINALS = PHOTOS / "collections-original"
COLLECTIONS = PHOTOS / "collections"
HERO = PHOTOS / "hero-avatar.png"
HERO_ORIGINAL = PHOTOS / "hero-avatar-original.png"

FLOOR = 200
CLIP = 240
MAX_CHROMA = 24
MIN_ENCLOSED_AREA = 600
EDGE_FADE = 48

# Off the page (marble) or a real scene, so they have no white backdrop.
SKIP = {"oriental-01", "oriental-02", "latina-01", "latina-04", "latina-07"}

# Beige studio shots: the backdrop is scaled so BEIGE_WHITE becomes white. The box
# protects the ivory mannequin neck, which is almost the same colour as the backdrop.
BEIGE_WHITE = (190, 181, 176)
BEIGE_NECK = {
    "latina-05": (449, 208, 576, 262),
    "latina-06": (451, 226, 572, 330),
    "latina-08": (447, 212, 577, 264),
    "latina-09": (452, 234, 568, 330),
}

# Bow loops of latina-03 that still show the old beige backdrop.
LATINA_03_LOOPS = [(280, 150, 308, 190), (482, 150, 562, 290)]


def level(value: int) -> int:
    if value <= FLOOR:
        return value
    if value >= CLIP:
        return 255
    return round(FLOOR + (value - FLOOR) * (255 - FLOOR) / (CLIP - FLOOR))


def channel_range(image: Image.Image) -> tuple[Image.Image, Image.Image]:
    red, green, blue = image.split()
    low = ImageChops.darker(ImageChops.darker(red, green), blue)
    high = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    return low, ImageChops.subtract(high, low)


def backdrop_mask(image: Image.Image) -> Image.Image:
    """Light neutral areas touching the border, plus large enclosed ones."""
    width, height = image.size
    low, chroma = channel_range(image)
    light = low.point(lambda v: 255 if v >= FLOOR else 0)
    neutral = chroma.point(lambda v: 255 if v <= MAX_CHROMA else 0)
    todo = bytearray(ImageChops.darker(light, neutral).tobytes())
    tones = low.tobytes()
    mask = bytearray(width * height)

    for start in range(width * height):
        if not todo[start]:
            continue
        todo[start] = 0
        region = [start]
        touches_border = False
        for index in region:
            x = index % width
            if x == 0 or x == width - 1 or index < width or index >= width * (height - 1):
                touches_border = True
            if x > 0 and todo[index - 1]:
                todo[index - 1] = 0
                region.append(index - 1)
            if x < width - 1 and todo[index + 1]:
                todo[index + 1] = 0
                region.append(index + 1)
            if index >= width and todo[index - width]:
                todo[index - width] = 0
                region.append(index - width)
            if index < width * (height - 1) and todo[index + width]:
                todo[index + width] = 0
                region.append(index + width)
        enclosed = (
            len(region) >= MIN_ENCLOSED_AREA
            and sum(tones[i] for i in region) / len(region) >= 242
        )
        if touches_border or enclosed:
            for index in region:
                mask[index] = 255
    return Image.frombytes("L", (width, height), bytes(mask))


def edge_fade(size: tuple[int, int]) -> Image.Image:
    """255 at the photo edge, falling to 0 at EDGE_FADE pixels inside."""
    width, height = size

    def ramp(length: int) -> bytes:
        return bytes(
            max(0, round(255 * (1 - min(i, length - 1 - i) / EDGE_FADE))) for i in range(length)
        )

    across = Image.frombytes("L", (width, 1), ramp(width)).resize(size)
    down = Image.frombytes("L", (1, height), ramp(height)).resize(size)
    return ImageChops.lighter(across, down)


def whiten_loops(image: Image.Image) -> None:
    pixels = image.load()
    for left, top, right, bottom in LATINA_03_LOOPS:
        for y in range(top, bottom):
            for x in range(left, right):
                pixel = pixels[x, y]
                tone = min(pixel)
                if tone >= 90:
                    lift = min(1.0, (tone - 90) / 80)
                    pixels[x, y] = tuple(round(c + (255 - c) * lift) for c in pixel)


def whiten_beige(image: Image.Image, neck: tuple[int, int, int, int]) -> Image.Image:
    """Scale the beige backdrop to white, including the blended pixels on the outline."""
    width, height = image.size
    low, chroma = channel_range(image)
    region = ImageChops.darker(
        low.point(lambda v: 255 if v >= 140 else 0),
        chroma.point(lambda v: 255 if v <= 34 else 0),
    )
    region.paste(0, neck)
    for corner in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        if region.getpixel(corner) == 255:
            ImageDraw.floodfill(region, corner, 128)
    mask = region.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(7))
    mask.paste(0, neck)
    lut = [min(255, round(v * 255 / white)) for white in BEIGE_WHITE for v in range(256)]
    return Image.composite(image.point(lut), image, mask)


def unify(source: Path, dest: Path) -> None:
    image = Image.open(source).convert("RGB")
    if source.stem in BEIGE_NECK:
        image = whiten_beige(image, BEIGE_NECK[source.stem])
    if source.stem == "latina-03":
        whiten_loops(image)
    mask = backdrop_mask(image)
    white = Image.new("RGB", image.size, (255, 255, 255))
    result = Image.composite(image.point([level(v) for v in range(256)] * 3), image, mask)
    result = Image.composite(white, result, ImageChops.multiply(mask, edge_fade(image.size)))
    if dest.suffix == ".jpg":
        result.save(dest, quality=97, subsampling=0)
    else:
        result.save(dest)

    border = ImageChops.multiply(mask, edge_fade(image.size).point(lambda v: 255 if v >= 240 else 0))
    darkest = channel_range(Image.composite(result, white, border))[0].getextrema()[0]
    print(f"{dest.name}: {result.size}, darkest backdrop tone at the edge = {darkest}")


def main() -> None:
    """Process everything, or only the names given, e.g. `latina-05 latina-06`."""
    only = set(sys.argv[1:])
    if not HERO_ORIGINAL.exists():
        shutil.copy2(HERO, HERO_ORIGINAL)
    if not only or HERO.stem in only:
        unify(HERO_ORIGINAL, HERO)
    for source in sorted(ORIGINALS.rglob("*")):
        if source.suffix not in {".png", ".jpg"} or source.stem in SKIP:
            continue
        if only and source.stem not in only:
            continue
        dest = COLLECTIONS / source.relative_to(ORIGINALS)
        # latina-03 starts from the version whitened by whiten-latina-03.py.
        unify(dest if source.stem == "latina-03" else source, dest)


if __name__ == "__main__":
    main()
