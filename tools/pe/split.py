"""Split a PE image into its pieces: headers, the raw data of each section, any
range of the file no section covers, and the overlay after the last section.

    python tools/pe/split.py orig/zz/mhf.exe build/zz/split/mhf

Writes `<piece>.bin` files and `pieces.txt` (`<file offset> <size> <name>` lines, in
file order), which `image.py` reads to build the image again.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pe  # noqa: E402


def pieces(img: pe.Image) -> list:
    """[(file offset, size, name)] covering the whole file, in order."""
    out = [(0, img.size_of_headers, "headers")]
    pos = img.size_of_headers
    for s in sorted((s for s in img.sections if s.raw_size), key=lambda s: s.raw_offset):
        if s.raw_offset < pos:
            sys.exit(f"{img.path}: section {s.label()} overlaps the previous piece")
        if s.raw_offset > pos:
            out.append((pos, s.raw_offset - pos, f"gap_{pos:08X}"))
        out.append((s.raw_offset, s.raw_size, f"{s.index}_{s.label().lstrip('.')}"))
        pos = s.raw_offset + s.raw_size
    if pos < len(img.data):
        out.append((pos, len(img.data) - pos, "overlay"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image", type=Path)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()

    img = pe.load(args.image)
    args.out.mkdir(parents=True, exist_ok=True)
    lines = []
    for offset, size, name in pieces(img):
        (args.out / f"{name}.bin").write_bytes(img.data[offset:offset + size])
        lines.append(f"{offset:#010x} {size:#010x} {name}")
    (args.out / "pieces.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
