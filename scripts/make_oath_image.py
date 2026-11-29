#!/usr/bin/env python3
"""
Turn a PNG or JPEG oath graphic into a web-ready WebP.

One image:

    python scripts/make_oath_image.py "%USERPROFILE%\\Downloads\\ride.png"

Several at once, named after the month:

    python scripts/make_oath_image.py "%USERPROFILE%\\Downloads\\*.png" --prefix 2026-12

The output goes to assets/oaths/ with a URL-safe, lowercase filename, so
"The Ride to Rohan.png" becomes "the-ride-to-rohan.webp". Images wider than
--width are scaled down; narrower ones are left alone. Transparency is kept.

Requires Pillow (`pip install pillow`), which is not needed to run the site.
"""

from __future__ import annotations

import argparse
import glob
import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover - only hit when Pillow is absent
    sys.exit("Pillow is required: pip install pillow")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT / "assets" / "oaths"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


def expand_inputs(patterns: list[str]) -> list[Path]:
    """Accept file names, shell wildcards and folders; drop duplicates."""
    found: list[Path] = []
    for raw in patterns:
        path = Path(raw).expanduser()
        if path.is_dir():
            hits = sorted(
                p for p in path.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES
            )
        else:
            hits = sorted(Path(p) for p in glob.glob(str(path)))
        found.extend(hits or [path])

    unique: list[Path] = []
    seen: set[Path] = set()
    for p in found:
        key = p.resolve()
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB"):
        if size < 1024 or unit == "MB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} MB"


def slug(name: str) -> str:
    """Predictable, URL-safe file names: 'The Ride to Rohan' -> 'the-ride-to-rohan'."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return cleaned or "oath"


def convert(src: Path, out_dir: Path, width: int, quality: int, prefix: str) -> Path | None:
    if not src.is_file():
        print(f"  skipped {src} (not found)")
        return None

    try:
        with Image.open(src) as im:
            has_alpha = im.mode in ("RGBA", "LA") or (
                im.mode == "P" and "transparency" in im.info
            )
            im = im.convert("RGBA" if has_alpha else "RGB")
            original = f"{im.width}x{im.height}"

            if im.width > width:
                im = im.resize(
                    (width, round(im.height * width / im.width)), Image.LANCZOS
                )

            out_dir.mkdir(parents=True, exist_ok=True)
            name = f"{prefix}{slug(src.stem)}".strip("-")
            out = out_dir / f"{name}.webp"
            existed = out.exists()
            im.save(out, "WEBP", quality=quality, method=6)
            final = f"{im.width}x{im.height}"
    except OSError as err:
        print(f"  failed {src.name}: {err}")
        return None

    verb = "replaced" if existed else "wrote"
    print(
        f"  {verb} {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}"
        f"  {original} {human_size(src.stat().st_size)} ->"
        f"  {final} {human_size(out.stat().st_size)}"
    )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert oath graphics to WebP for assets/oaths/."
    )
    parser.add_argument("inputs", nargs="+", help="PNG/JPEG files to convert")
    parser.add_argument(
        "--out-dir", default=str(DEFAULT_OUT_DIR),
        help="where the .webp files go (default: assets/oaths)",
    )
    parser.add_argument(
        "--prefix", default="",
        help="prepended to each name, e.g. 2026-12 (a dash is added)",
    )
    parser.add_argument(
        "--width", type=int, default=1600,
        help="maximum width in pixels (default: 1600)",
    )
    parser.add_argument(
        "--quality", type=int, default=82,
        help="WebP quality, 1-100 (default: 82)",
    )
    args = parser.parse_args()

    out_dir = Path(args.out_dir).expanduser()
    prefix = f"{slug(args.prefix)}-" if args.prefix else ""
    inputs = expand_inputs(args.inputs)

    print(f"Converting {len(inputs)} image(s) to WebP:")
    written = [convert(p, out_dir, args.width, args.quality, prefix) for p in inputs]
    done = [w for w in written if w]
    if not done:
        sys.exit("Nothing was written.")
    print(f"{len(done)} file(s) ready in {out_dir}")


if __name__ == "__main__":
    main()
