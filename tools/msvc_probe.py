#!/usr/bin/env python3
"""Compile a probe file and compare its functions with the original image.

    python tools/msvc_probe.py tools/probes/mhf_leaf.cpp [--image orig/zz/mhf.exe]
                               [--toolchain build/compilers/msvc10sp1] [-v] -- /O1 ...

A probe function is named `func_<address>` (C linkage) after the address of the
function it copies. Its bytes in the object are compared with the image's at that
address; the four bytes of each relocation are left out (their targets are not
checked). The last line is `<identical>/<functions> <flags>`.

With `/GL` the object holds no code: this tool then only reports that; link-time
code generation needs a link step.
"""

import argparse
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pe"))
import pe  # noqa: E402

NAME = re.compile(r"^[_@]?func_([0-9A-Fa-f]{8})(?:@\d+)?$")


def coff_functions(path: Path) -> dict:
    """{symbol name: (code bytes, [relocation offsets inside the function])}."""
    data = path.read_bytes()
    machine, nsec, _, symtab, nsym, opt, _ = struct.unpack_from("<HHIIIHH", data, 0)
    if machine != 0x14C:
        return {}
    strtab = symtab + 18 * nsym

    def name_of(raw: bytes) -> str:
        if raw[:4] == b"\0\0\0\0":
            off = strtab + struct.unpack("<I", raw[4:8])[0]
            return data[off:data.index(b"\0", off)].decode("latin-1")
        return raw.rstrip(b"\0").decode("latin-1")

    sections = []
    for i in range(nsec):
        base = 20 + opt + 40 * i
        size, raw, relptr = struct.unpack_from("<III", data, base + 16)
        nrel = struct.unpack_from("<H", data, base + 32)[0]
        flags = struct.unpack_from("<I", data, base + 36)[0]
        relocs = [struct.unpack_from("<I", data, relptr + 10 * r)[0] for r in range(nrel)]
        sections.append((data[raw:raw + size] if raw else b"", relocs, flags))

    symbols, i = [], 0
    while i < nsym:
        raw = data[symtab + 18 * i:symtab + 18 * i + 18]
        value, section, typ, storage, aux = struct.unpack_from("<IhHBB", raw, 8)
        symbols.append((name_of(raw[:8]), value, section, typ, storage))
        i += 1 + aux

    out = {}
    for name, value, section, typ, storage in symbols:
        if section <= 0 or typ != 0x20 or not sections[section - 1][2] & 0x20:
            continue
        code, relocs, _ = sections[section - 1]
        later = [v for n, v, s, t, _ in symbols if s == section and t == 0x20 and v > value]
        end = min(later) if later else len(code)
        body = code[value:end]
        out[name] = (body, [r - value for r in relocs if value <= r < end])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", type=Path)
    ap.add_argument("--image", type=Path, default=ROOT / "orig/zz/mhf.exe")
    ap.add_argument("--toolchain", type=Path, default=ROOT / "build/compilers/msvc10sp1")
    ap.add_argument("-v", "--verbose", action="store_true", help="hex of both sides when they differ")
    ap.add_argument("flags", nargs="*", help="compiler flags, after --")
    args = ap.parse_args()

    tc = args.toolchain.resolve()
    env = dict(os.environ)
    env["PATH"] = f"{tc / 'bin'};{env['PATH']}"
    env["INCLUDE"] = f"{tc / 'include'};{tc / 'sdk' / 'include'}"
    img = pe.load(args.image)

    with tempfile.TemporaryDirectory() as tmp:
        obj = Path(tmp) / "probe.obj"
        run = subprocess.run([str(tc / "bin" / "cl.exe"), "/nologo", "/c", *args.flags,
                              f"/Fo{obj}", str(args.source.resolve())],
                             env=env, cwd=tmp, capture_output=True, text=True, errors="replace")
        if run.returncode:
            sys.exit(run.stdout + run.stderr)
        functions = coff_functions(obj)

    flags = " ".join(args.flags)
    probes = {n: f for n, f in functions.items() if NAME.match(n)}
    if not probes:
        sys.exit(f"0/0 {flags} (no code in the object: /GL, or no func_<address> function)")
    good = 0
    for name in sorted(probes):
        body, relocs = probes[name]
        va = int(NAME.match(name).group(1), 16)
        orig = img.read_rva(va - img.image_base, len(body))
        masked = set()
        for r in relocs:
            masked.update(range(r, r + 4))
        diff = [i for i in range(len(body)) if i not in masked and (i >= len(orig) or body[i] != orig[i])]
        if not diff:
            good += 1
            print(f"{name}: identical ({len(body):#x} bytes, {len(relocs)} relocations)")
        else:
            print(f"{name}: {len(diff)} of {len(body)} bytes differ, first at +{diff[0]:#x}")
            if args.verbose:
                print(f"  ours {body.hex()}\n  orig {orig.hex()}")
    print(f"{good}/{len(probes)} {flags}")


if __name__ == "__main__":
    main()
