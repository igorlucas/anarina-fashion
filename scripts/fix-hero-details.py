"""Paste the corrected hands and the gold stone earring into the hero artwork.

Only the masked areas change; the rest of hero-dancer-green-v1.jpg stays as it was.
Run navy-hero.py afterwards to rebuild the navy version used by the page.
"""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

PHOTOS = Path(__file__).resolve().parents[1] / "dev-assets" / "photography"
SOURCE = PHOTOS / "hero-dancer-green-v1.jpg"
DEST = PHOTOS / "hero-dancer-green.jpg"
# name: (crop box in the artwork, mask polygon in the 1024px corrected crop, feather)
FIXES = {
    "left": ((150, 0, 406, 256), [(170, 25), (420, 25), (640, 220), (745, 370), (640, 440), (480, 420), (190, 345)], 14),
    "right": ((768, 570, 1024, 826), [(480, 390), (620, 310), (800, 390), (1000, 460), (1005, 720), (900, 790), (620, 770), (500, 520)], 14),
    "ear": ((540, 130, 740, 330), [(440, 400), (540, 400), (560, 480), (550, 640), (420, 640), (415, 480)], 12),
}


STONE = (485, 478, 23)  # centre and radius of the stud in the 1024px ear crop
STONE_SCALE = 1.65


def brighten_stone(ear: Image.Image) -> Image.Image:
    """Enlarge the stud and add a glint so it still reads at page size."""
    x, y, r = STONE
    side = round(2 * r * STONE_SCALE)
    stone = ear.crop((x - r, y - r, x + r, y + r)).resize((side, side), Image.LANCZOS)
    stone = ImageEnhance.Brightness(ImageEnhance.Color(stone).enhance(1.25)).enhance(1.2)
    mask = Image.new("L", (side, side), 0)
    ImageDraw.Draw(mask).ellipse((2, 2, side - 3, side - 3), fill=255)
    y += 6
    ear.paste(stone, (x - side // 2, y - side // 2), mask.filter(ImageFilter.GaussianBlur(1.5)))
    glint = Image.new("RGB", ear.size)
    draw = ImageDraw.Draw(glint)
    gx, gy = x - 8, y - 10
    for length, width in ((44, 4), (24, 7)):
        draw.polygon([(gx - length, gy), (gx, gy - width), (gx + length, gy), (gx, gy + width)], fill=(255, 236, 180))
        draw.polygon([(gx, gy - length), (gx + width, gy), (gx, gy + length), (gx - width, gy)], fill=(255, 236, 180))
    glow = Image.new("RGB", ear.size)
    ImageDraw.Draw(glow).ellipse((x - 34, y - 34, x + 34, y + 34), fill=(90, 66, 22))
    ear = ImageChops.screen(ear, glow.filter(ImageFilter.GaussianBlur(16)))
    return ImageChops.screen(ear, glint.filter(ImageFilter.GaussianBlur(1.6)))


def main() -> None:
    image = Image.open(SOURCE).convert("RGB")
    for name, (box, polygon, feather) in FIXES.items():
        size = (box[2] - box[0], box[3] - box[1])
        fixed = Image.open(PHOTOS / "hero-fixes" / f"{name}.jpg").convert("RGB")
        if name == "ear":
            fixed = brighten_stone(fixed)
        mask = Image.new("L", fixed.size, 0)
        ImageDraw.Draw(mask).polygon([(x * fixed.width / 1024, y * fixed.height / 1024) for x, y in polygon], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(feather))
        image.paste(fixed.resize(size, Image.LANCZOS), box[:2], mask.resize(size, Image.LANCZOS))
    image.save(DEST, quality=96, subsampling=0)
    print(DEST.name, image.size)


if __name__ == "__main__":
    main()
