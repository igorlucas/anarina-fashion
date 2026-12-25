"""Shift the black backdrop of the hero artwork to the navy of the page theme."""

from pathlib import Path

from PIL import Image, ImageChops

PHOTOS = Path(__file__).resolve().parents[1] / "dev-assets" / "photography"
SOURCE = PHOTOS / "hero-dancer-green.jpg"
DEST = PHOTOS / "hero-dancer-navy.jpg"
NAVY = (15, 32, 48)
BLACK = (13, 13, 14)
LUMA_END = 130
CHROMA_END = 42


def main() -> None:
    image = Image.open(SOURCE).convert("RGB")
    red, green, blue = image.split()
    high = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    low = ImageChops.darker(ImageChops.darker(red, green), blue)
    dark = image.convert("L").point(lambda v: max(0, round(255 * (1 - v / LUMA_END))) if v > 14 else 255)
    neutral = ImageChops.subtract(high, low).point(lambda v: max(0, round(255 * (1 - v / CHROMA_END))))
    lifted = image.point([min(255, v + NAVY[c] - BLACK[c]) for c in range(3) for v in range(256)])
    result = Image.composite(lifted, image, ImageChops.multiply(dark, neutral))
    result.save(DEST, quality=95, subsampling=0)
    print(DEST.name, result.size, "corner", result.getpixel((8, 8)), "right", result.getpixel((1000, 20)))


if __name__ == "__main__":
    main()
