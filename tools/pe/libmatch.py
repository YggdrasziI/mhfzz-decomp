#!/usr/bin/env python3
"""Find the code of static libraries in an image and name it.

    python tools/pe/libmatch.py <image> <library>... [-o symbols.txt] [-v]

Every code section of every object of the libraries is searched in the executable
sections of the image, the 4 bytes of each relocation left out. A section found at
exactly one place gives the address of the symbols it defines; a section found at
several places is kept only when its relocations point to symbols already known,
at one place only. Relocations of the placed sections then give the address of the
symbols they refer to (data, and functions not placed directly).

Output lines: `<address> <function|data> <linker name>  # <object>`, sorted by
address. A name seen at two addresses is dropped and reported.
"""

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pe  # noqa: E402

DIR32, DIR32NB, REL32 = 6, 7, 0x14
MIN_FIXED = 8          # bytes outside relocations a section needs to be searched


def archive_members(data: bytes):
    """(member name, member bytes) of a library; linker members are skipped."""
    if data[:8] != b"!<arch>\n":
        raise ValueError("not a library")
    pos, longnames = 8, b""
    while pos + 60 <= len(data):
        header = data[pos:pos + 60]
        name = header[:16].rstrip()
        size = int(header[48:58])
        body = data[pos + 60:pos + 60 + size]
        pos += 60 + size + (size & 1)
        if name == b"/":
            continue
        if name == b"//":
            longnames = body
            continue
        if name.startswith(b"/"):
            start = int(name[1:])
            name = longnames[start:longnames.index(b"\0", start)]
        yield name.rstrip(b"/").decode("latin-1"), body


def parse_object(data: bytes):
    """Code sections of a COFF object: list of dicts (bytes, relocations, symbols)."""
    if len(data) < 20:
        return []
    machine, nsections, _, symptr, nsyms, opt, _ = struct.unpack_from("<HHIIIHH", data, 0)
    if machine != 0x14C or (machine == 0 and nsections == 0xFFFF):
        return []
    strings = symptr + 18 * nsyms

    def name_of(raw: bytes) -> str:
        if raw[:4] == b"\0\0\0\0":
            start = strings + struct.unpack_from("<I", raw, 4)[0]
            return data[start:data.index(b"\0", start)].decode("latin-1")
        return raw.rstrip(b"\0").decode("latin-1")

    symbols, i = [], 0                       # by index: (name, value, section, class) or None
    while i < nsyms:
        raw = data[symptr + 18 * i:symptr + 18 * i + 18]
        value, section, _, klass, aux = struct.unpack_from("<IhHBB", raw, 8)
        symbols.append((name_of(raw[:8]), value, section, klass))
        symbols.extend([None] * aux)
        i += 1 + aux
    out = []
    for n in range(nsections):
        at = 20 + opt + 40 * n
        _, _, size, rawptr, relptr, _, nrel, _, flags = struct.unpack_from("<IIIIIIHHI", data, at + 8)
        if not flags & 0x20 or not size or not rawptr:
            continue
        relocations = []
        for k in range(nrel):
            offset, index, kind = struct.unpack_from("<IIH", data, relptr + 10 * k)
            if index < len(symbols) and symbols[index]:
                relocations.append((offset, symbols[index], kind))
        defined = [(s[0], s[1]) for s in symbols if s and s[2] == n + 1 and s[3] == 2]
        out.append({"bytes": data[rawptr:rawptr + size], "relocations": relocations, "symbols": defined})
    return out


def mask_of(section: dict) -> bytearray:
    mask = bytearray(b"\x01" * len(section["bytes"]))
    for offset, _, kind in section["relocations"]:
        if kind in (DIR32, DIR32NB, REL32):
            mask[offset:offset + 4] = b"\0\0\0\0"
    return mask


def places(section: dict, areas: list) -> list:
    """Addresses where the section's bytes are, relocations left out."""
    body, mask = section["bytes"], mask_of(section)
    if sum(mask) < MIN_FIXED:
        return []
    best, start, run = (0, 0), 0, 0          # longest run without relocation
    for i, m in enumerate(mask):
        if m:
            run += 1
            if run > best[1]:
                best = (i - run + 1, run)
        else:
            run = 0
    anchor_at, anchor_len = best
    anchor = body[anchor_at:anchor_at + anchor_len]
    fixed = [i for i, m in enumerate(mask) if m]
    found = []
    for base, data in areas:
        pos = data.find(anchor)
        while pos >= 0:
            first = pos - anchor_at
            if first >= 0 and first + len(body) <= len(data) and \
                    all(data[first + i] == body[i] for i in fixed):
                found.append(base + first)
            pos = data.find(anchor, pos + 1)
    return found


def targets(section: dict, at: int, img: pe.Image) -> list:
    """(symbol, kind, address the image refers to) for each relocation of a placed section."""
    out = []
    for offset, symbol, kind in section["relocations"]:
        if kind not in (DIR32, REL32):
            continue
        (word,) = struct.unpack("<I", img.read_rva(at + offset - img.image_base, 4))
        (addend,) = struct.unpack_from("<I", section["bytes"], offset)
        value = word - addend if kind == DIR32 else word + at + offset + 4 - addend
        out.append((symbol, kind, (value - symbol[1] * (symbol[3] == 3)) & 0xFFFFFFFF))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image", type=Path)
    ap.add_argument("libraries", nargs="+", type=Path)
    ap.add_argument("-o", "--output", type=Path)
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    img = pe.load(args.image)
    areas = [(img.image_base + s.rva, img.read_rva(s.rva, s.vsize)) for s in img.sections
             if s.flags & 0x20000000]
    sections = []
    for library in args.libraries:
        for member, body in archive_members(library.read_bytes()):
            for section in parse_object(body):
                section["object"] = f"{library.name}({member.replace(chr(92), '/').rsplit('/', 1)[-1]})"
                sections.append(section)

    known, clash = {}, set()                 # {name: (address, kind, object)}

    def learn(name: str, address: int, kind: str, source: str) -> None:
        if name in known and known[name][0] != address:
            clash.add(name)
        known.setdefault(name, (address, kind, source))

    placed, pending = [], []
    for section in sections:
        hits = places(section, areas)
        if len(hits) == 1:
            placed.append((section, hits[0]))
        elif hits:
            pending.append((section, hits))
    for section, at in placed:
        for name, value in section["symbols"]:
            learn(name, at + value, "function", section["object"])
    changed = True
    while changed:                           # relocations teach names; names settle the ambiguous
        changed = False
        for section, at in placed:
            for symbol, kind, address in targets(section, at, img):
                if symbol[3] == 2 and symbol[0] not in known:
                    learn(symbol[0], address, "function" if kind == REL32 else "data", section["object"])
                    changed = True
        for entry in list(pending):
            section, hits = entry
            good = []
            for at in hits:
                refs = [(s, a) for s, _, a in targets(section, at, img) if s[3] == 2 and s[0] in known]
                if refs and all(known[s[0]][0] == a for s, a in refs):
                    good.append(at)
            if len(good) == 1:
                pending.remove(entry)
                placed.append((section, good[0]))
                for name, value in section["symbols"]:
                    learn(name, good[0] + value, "function", section["object"])
                changed = True

    for name in clash:
        del known[name]
    low = img.image_base
    high = img.image_base + img.size_of_image
    lines = [f"{address:08X} {kind} {name}  # {source}"
             for name, (address, kind, source) in known.items() if low <= address < high]
    lines.sort()
    text = ("# Generated by tools/pe/libmatch.py: library code found in the image, and what it refers to.\n"
            + "\n".join(lines) + "\n")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8", newline="\n")
    elif args.verbose:
        sys.stdout.write(text)
    code = sorted((at, len(s["bytes"])) for s, at in placed)
    covered = sum(size for _, size in code)
    print(f"{len(sections)} code sections, {len(placed)} placed ({covered} bytes, "
          f"{code[0][0]:#x}-{code[-1][0] + code[-1][1]:#x}), {len(pending)} ambiguous, "
          f"{len(lines)} names, {len(clash)} dropped (two addresses)")


if __name__ == "__main__":
    main()
