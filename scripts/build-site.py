"""Copy into dist/ only the files the public landing page needs.

The repository also holds working files (scripts, notes, original photos, the brand
board). Publishing just dist/ keeps those off the public site.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PAGE = "index.html"
REFERENCE = re.compile(r"""(?:src|href)=["']([^"'#?]+)|["'](dev-assets/[^"'?]+)""")


def local_files(page: Path) -> set[Path]:
    found = set()
    for match in REFERENCE.finditer(page.read_text(encoding="utf-8")):
        ref = match.group(1) or match.group(2)
        if re.match(r"^(https?:|mailto:|tel:|//)", ref):
            continue
        path = (page.parent / ref).resolve()
        if path.is_file():
            found.add(path)
            if path.suffix == ".css":
                found |= local_files(path)
    return found


def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    files = {ROOT / PAGE} | local_files(ROOT / PAGE)
    for source in sorted(files):
        target = DIST / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    size = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    print(f"dist: {len(files)} files, {size / 1_048_576:.1f} MB")


if __name__ == "__main__":
    main()
