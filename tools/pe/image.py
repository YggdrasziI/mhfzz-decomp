"""Build a PE image from the pieces `split.py` wrote.

    python tools/pe/image.py build/zz/split/mhf build/zz/mhf.exe

Each piece is laid at the file offset `pieces.txt` gives; a piece of the wrong size
or a hole between two pieces is an error.
"""

import argparse
import sys
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pieces", type=Path, help="folder of pieces.txt")
    ap.add_argument("out", type=Path)
    args = ap.parse_args()

    image = bytearray()
    for line in (args.pieces / "pieces.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        offset, size, name = line.split()
        offset, size = int(offset, 16), int(size, 16)
        blob = (args.pieces / f"{name}.bin").read_bytes()
        if len(blob) != size:
            sys.exit(f"{name}: {len(blob):#x} bytes, {size:#x} expected")
        if offset != len(image):
            sys.exit(f"{name}: at {offset:#x}, the image is {len(image):#x} bytes so far")
        image += blob
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(image)


if __name__ == "__main__":
    main()
