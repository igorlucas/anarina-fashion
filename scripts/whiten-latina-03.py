"""Replace the beige studio backdrop of latina-03 with the same white as the other dresses."""

from __future__ import annotations

from collections import deque
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "dev-assets" / "photography" / "collections-original" / "latina" / "latina-03.jpg"
DEST = ROOT / "dev-assets" / "photography" / "collections" / "latina" / "latina-03.jpg"
PREVIEW = ROOT / "dev-assets" / "photography" / "_fill-preview" / "latina-03-white.jpg"
WHITE = (249, 249, 251)


def is_backdrop(pixel: tuple[int, int, int]) -> bool:
    red, green, blue = pixel
    chroma = max(pixel) - min(pixel)
    return min(pixel) >= 168 and chroma <= 58 and red >= green - 2 and green >= blue - 6


def backdrop_mask(image: Image.Image) -> Image.Image:
    width, height = image.size
    pixels = image.load()
    mask = Image.new("L", (width, height), 0)
    marked = mask.load()
    queue = deque()
    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))
    seen = set()
    while queue:
        x, y = queue.popleft()
        if (x, y) in seen or not (0 <= x < width and 0 <= y < height):
            continue
        seen.add((x, y))
        if not is_backdrop(pixels[x, y]):
            continue
        marked[x, y] = 255
        queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return mask


def soften_edge(image: Image.Image, mask: Image.Image) -> Image.Image:
    """Lift leftover beige fringe on the silhouette without bleaching the black lace."""
    width, height = image.size
    source = image.load()
    cover = mask.load()
    cleaned = image.copy()
    out = cleaned.load()
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            if cover[x, y] == 255:
                continue
            near = (
                cover[x - 1, y] == 255
                or cover[x + 1, y] == 255
                or cover[x, y - 1] == 255
                or cover[x, y + 1] == 255
            )
            if not near:
                continue
            pixel = source[x, y]
            if is_backdrop(pixel) or (min(pixel) >= 140 and (max(pixel) - min(pixel)) <= 62):
                cover[x, y] = 255
                out[x, y] = WHITE
    return cleaned


def main() -> None:
    source = Image.open(SOURCE).convert("RGB")
    mask = backdrop_mask(source)
    cleaned = soften_edge(source, mask)
    mask = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    white = Image.new("RGB", source.size, WHITE)
    result = Image.composite(white, cleaned, mask)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    result.save(PREVIEW, quality=95)
    result.save(DEST, quality=95)
    corner = result.getpixel((2, 2))
    print(f"saved {DEST.name} {result.size} corner {corner}")


if __name__ == "__main__":
    main()
