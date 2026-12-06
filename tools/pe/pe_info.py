"""Inventory of a PE image: headers, sections, directories, Rich header, imports,
exports, debug directory, relocation count.

    python tools/pe/pe_info.py orig/zz/mhf.exe [--imports] [--entropy]
"""

import argparse
import hashlib
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pe  # noqa: E402


def entropy(blob: bytes) -> float:
    if not blob:
        return 0.0
    counts = [0] * 256
    for b in blob:
        counts[b] += 1
    n = len(blob)
    return -sum(c / n * math.log2(c / n) for c in counts if c)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file")
    ap.add_argument("--imports", action="store_true", help="list every imported name")
    ap.add_argument("--entropy", action="store_true", help="entropy of each section's raw data")
    args = ap.parse_args()

    img = pe.load(args.file)
    data = img.data
    print(f"{img.path.name}: {len(data)} bytes, SHA-1 {hashlib.sha1(data).hexdigest()}")
    stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(img.timestamp))
    print(f"machine {img.machine:#x}, characteristics {img.characteristics:#x}, "
          f"timestamp {img.timestamp:#x} ({stamp} UTC)")
    print(f"linker {img.linker[0]}.{img.linker[1]}, OS {img.os_version[0]}.{img.os_version[1]}, "
          f"subsystem {img.subsystem} version {img.subsystem_version[0]}.{img.subsystem_version[1]}, "
          f"DLL characteristics {img.dll_characteristics:#x}")
    print(f"image base {img.image_base:#x}, entry RVA {img.entry_rva:#x}, "
          f"size of image {img.size_of_image:#x}, headers {img.size_of_headers:#x}, "
          f"alignment {img.section_align:#x} / {img.file_align:#x}")
    computed = img.computed_checksum()
    print(f"checksum {img.checksum:#x}, computed {computed:#x} "
          f"({'same' if computed == img.checksum else 'DIFFERENT'})")

    print("\nsections:")
    for s in img.sections:
        line = (f"  {s.index} {s.label():<8} rva {s.rva:#010x} vsize {s.vsize:#010x} "
                f"raw {s.raw_offset:#010x}+{s.raw_size:#010x} {s.perms()} flags {s.flags:#010x}")
        if args.entropy:
            line += f" entropy {entropy(data[s.raw_offset:s.raw_offset + s.raw_size]):.2f}"
        print(line)
    overlay = img.end_of_sections()
    print(f"  end of raw data {overlay:#x}, overlay {len(data) - overlay} bytes")
    e = img.section_of_rva(img.entry_rva)
    print(f"  entry point in {e.label() if e else '(no section)'}")

    print("\ndirectories:")
    for name, rva, size in img.directories:
        if rva or size:
            s = img.section_of_rva(rva)
            print(f"  {name:<14} rva {rva:#010x} size {size:#x} in {s.label() if s else '-'}")

    print(f"\nRich header: {len(img.rich)} entries"
          + (f", key {img.rich_key:#010x}" if img.rich_key is not None else ""))
    for r in img.rich:
        print(f"  product {r.product:#06x} ({r.product:>3}) build {r.build:>5} count {r.count}")

    dll, exports = img.exports()
    print(f"\nexports: {len(exports)}" + (f" (name {dll})" if dll else ""))
    for ordinal, rva, name in exports:
        print(f"  {ordinal} {rva:#010x} {name}")

    imports = img.imports()
    print(f"\nimports: {len(imports)} libraries, {sum(len(n) for _, n in imports)} functions")
    for lib, names in imports:
        print(f"  {lib}: {len(names)}" + (": " + ", ".join(names) if args.imports else ""))

    print("\ndebug directory:")
    for typ, stamp, size, rva, off, pdb in img.debug_entries():
        print(f"  type {typ} size {size:#x} rva {rva:#x} file {off:#x} {pdb}")

    relocs = img.relocations()
    kinds = sorted({t for _, t in relocs})
    print(f"\nbase relocations: {len(relocs)}" + (f" (types {kinds})" if relocs else ""))


if __name__ == "__main__":
    main()
