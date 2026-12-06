#!/usr/bin/env python3
"""Compile source units with /GL, link them with /LTCG against the original image's
addresses, and compare every function with the original, relocation targets
included.

    python tools/link_compare.py [--module mhf] [-v] [--keep <dir>] [sources...]

Default sources: `src/<module>/**/*.cpp`. Functions and globals carry address names
(`func_<address>`, `D_<address>`, C linkage; other names in `config/<version>/<module>/symbols.txt` and `runtime_symbols.txt`).
What the sources do not define is
given to the linker as absolute symbols: `func_` / `D_` names at the address of
their name, imports at their slot of the original import address table. So the
linked code refers to the original addresses, and nothing but the units is linked.

A function is identical when its instructions are the original's, where:
- a direct call or jump out of the function reaches the same address, or one of
  our functions named after that address;
- an address operand is equal, or points in our image to a symbol named after the
  original address, or to bytes equal to the original's at that address (string
  and constant literals).

The last line is `<identical>/<functions> identical`.
"""

import argparse
import bisect
import os
import re
import struct
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

from capstone import x86_const as x86

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pe"))
import functions  # noqa: E402
import pe  # noqa: E402

OUR_BASE = 0x70000000          # far from any original address
# address names as the linker sees them: C (`_func_00401894`), stdcall (`_func_00402DA5@16`)
# or C++ (`?func_00402242@@YAHH@Z`)
ADDR_NAME = re.compile(r"^[_@?]?(?:func|D)_([0-9A-Fa-f]{8})(?:@.*)?$")
IS_FUNCTION = re.compile(r"^[_@?]?func_")
UNRESOLVED = re.compile(r'unresolved external symbol (?:"[^"]*" \()?([^\s)]+)')
MAP_LINE = re.compile(r"^ [0-9a-f]{4}:[0-9a-f]{8}\s+(\S+)\s+([0-9a-f]{8}) (f )?\s*(?:i )?\s*(\S.*?)$", re.M)


def import_slots(img: pe.Image) -> dict:
    """{imported name: address of its slot in the original import address table}."""
    out = {}
    rva, _ = img.directory("import")
    while rva:
        ilt, _, _, name, iat = struct.unpack("<5I", img.read_rva(rva, 20))
        if not name and not iat:
            break
        thunk, k = ilt or iat, 0
        while True:
            (v,) = struct.unpack("<I", img.read_rva(thunk + 4 * k, 4))
            if not v:
                break
            if not v >> 31:
                out[img.cstring(v + 2)] = img.image_base + iat + 4 * k
            k += 1
        rva += 20
    return out


def absolute_object(symbols: dict) -> bytes:
    """A COFF object with no section that defines `symbols` as absolute values."""
    strings, records = b"", b""
    for name, value in sorted(symbols.items()):
        raw = name.encode("latin-1")
        if len(raw) <= 8:
            field = raw.ljust(8, b"\0")
        else:
            field = struct.pack("<II", 0, 4 + len(strings))
            strings += raw + b"\0"
        records += field + struct.pack("<IhHBB", value, -1, 0, 2, 0)
    header = struct.pack("<HHIIIHH", 0x14C, 0, 0, 20, len(symbols), 0, 0)
    return header + records + struct.pack("<I", 4 + len(strings)) + strings


def stub_object(names: list) -> bytes:
    """A COFF object whose code section holds one `int3` per name, each named.

    A call to an absolute symbol is turned into a call through a pointer; a call to
    a stub stays direct, and the map tells which original function the stub is."""
    code = b"\xCC" * len(names)
    strings, records = b"", b""
    for i, name in enumerate(names):
        raw = name.encode("latin-1")
        if len(raw) <= 8:
            field = raw.ljust(8, b"\0")
        else:
            field = struct.pack("<II", 0, 4 + len(strings))
            strings += raw + b"\0"
        records += field + struct.pack("<IhHBB", i, 1, 0x20, 2, 0)
    data_at = 20 + 40
    section = b".text\0\0\0" + struct.pack("<IIIIIIHHI", 0, 0, len(code), data_at, 0, 0, 0, 0,
                                             0x60100020)   # code, execute, read, align 1
    header = struct.pack("<HHIIIHH", 0x14C, 1, 0, data_at + len(code), len(names), 0, 0)
    return header + section + code + records + struct.pack("<I", 4 + len(strings)) + strings


def pin_object(names: list) -> bytes:
    """A native COFF object with one direct call to each named function.

    A function called from native code keeps its standard calling convention and
    all its parameters, as one called from code the sources do not have."""
    data = b"\xE8\0\0\0\0" * len(names)
    strings, records, relocations = b"", b"", b""
    for i, name in enumerate(names):
        raw = name.encode("latin-1")
        if len(raw) <= 8:
            field = raw.ljust(8, b"\0")
        else:
            field = struct.pack("<II", 0, 4 + len(strings))
            strings += raw + b"\0"
        records += field + struct.pack("<IhHBB", 0, 0, 0x20, 2, 0)
        relocations += struct.pack("<IIH", 5 * i + 1, i, 0x14)   # REL32
    data_at = 20 + 40
    section = b".text\0\0\0" + struct.pack("<IIIIIIHHI", 0, 0, len(data), data_at, data_at + len(data), 0,
                                          len(names), 0, 0x60100020)
    header = struct.pack("<HHIIIHH", 0x14C, 1, 0, data_at + len(data) + len(relocations), len(names), 0, 0)
    return header + section + data + relocations + records + struct.pack("<I", 4 + len(strings)) + strings


def outside_users(orig: pe.Image, code: "functions.Code", addresses: list) -> set:
    """Source functions the original also reaches from code that is not in the sources:
    a direct call or jump from elsewhere, or their address stored anywhere."""
    ranges = [(a, code.follow(a)["end"]) for a in addresses]
    wanted, found = set(addresses), set()
    for section in orig.sections:
        start = orig.image_base + section.rva
        data = orig.read_rva(section.rva, section.vsize)
        for i in range(len(data) - 3):
            (word,) = struct.unpack_from("<I", data, i)
            site = start + i
            direct = (site + 4 + word) & 0xFFFFFFFF
            if i and data[i - 1] in (0xE8, 0xE9) and direct in wanted:
                if not any(a <= site < b for a, b in ranges):
                    found.add(direct)
            if word in wanted and not any(a <= site < b for a, b in ranges):
                found.add(word)
    return found


def run(cmd: list, cwd: Path, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, capture_output=True,
                          text=True, errors="replace")


class Comparison:
    def __init__(self, ours: pe.Image, orig: pe.Image, names: dict, known: dict):
        self.ours, self.orig, self.known = ours, orig, known
        self.our_code, self.orig_code = functions.Code(ours), functions.Code(orig)
        self.names = names                      # {our address: symbol name}
        self.our_end = ours.image_base + ours.size_of_image
        self.unnamed = {}                       # {our symbol with no original address: original target}
        self.statics = {}                       # {our unnamed writable address: original address}
        self.named = {v[0] for v in known.values()}
        self.starts = sorted(a for a, n in names.items() if not n.startswith("__catch$"))    # catch blocks are inside

    def in_ours(self, va: int) -> bool:
        return self.ours.image_base <= va < self.our_end

    def same_target(self, ours: int, orig: int) -> bool:
        if ours == orig:
            return True
        if not self.in_ours(ours):
            return False
        name = self.names.get(ours, "")
        m = ADDR_NAME.match(name)
        if m:
            return int(m.group(1), 16) == orig
        if name in self.known:
            return self.known[name][0] == orig
        if name:
            self.unnamed.setdefault(name, set()).add(orig)
        section = self.ours.section_of_rva(ours - self.ours.image_base)
        if not name and section is not None and section.flags & pe.SCN_MEM_WRITE:
            # a variable with no public name (static in a function): the same original
            # address at every use, and one of ours per original address
            if ours in self.statics:
                return self.statics[ours] == orig
            if orig in self.named or orig in self.statics.values():
                return False
            self.statics[ours] = orig
            return True
        # an item of our image with no address name (literal): same bytes as the original's
        a = self.ours.read_rva(ours - self.ours.image_base, 256)
        b = self.orig.read_rva(orig - self.orig.image_base, 256)
        if not a or not b:
            return False
        n = a.index(b"\0") + 1 if b"\0" in a else len(a)
        return a[:max(n, 4)] == b[:max(n, 4)]

    def function(self, ours_va: int, orig_va: int) -> tuple:
        """(differences of one function, its size); no difference = identical."""
        end = self.our_code.follow(ours_va)["end"]
        first = self.our_code.insn(ours_va)
        if first is not None and first.mnemonic == "jmp" and first.operands[0].type == x86.X86_OP_IMM:
            end = ours_va + first.size          # a function that is one jump to another
        after = bisect.bisect_right(self.starts, ours_va)       # a tail jump forward is not part of it
        if after < len(self.starts):
            end = min(end, self.starts[after])
        diffs, off = [], 0
        while ours_va + off < end:
            a = self.our_code.insn(ours_va + off)
            b = self.orig_code.insn(orig_va + off)
            where = f"+{off:#x}"
            if a is None or b is None:
                diffs.append(f"{where}: cannot disassemble")
                break
            if a.size != b.size or a.mnemonic != b.mnemonic:
                diffs.append(f"{where}: {a.mnemonic} {a.op_str} | {b.mnemonic} {b.op_str}")
                if a.size != b.size:
                    break
            elif bytes(a.bytes) != bytes(b.bytes) or self.leaves(a, ours_va, end):
                if not self.operands_match(a, b, ours_va, end):
                    diffs.append(f"{where}: {a.mnemonic} {a.op_str} | {b.mnemonic} {b.op_str}")
            off += a.size
        return diffs, end - ours_va

    def leaves(self, ins, start: int, end: int) -> bool:
        """A direct call or jump whose target is outside the function."""
        if x86.X86_GRP_CALL in ins.groups or x86.X86_GRP_JUMP in ins.groups:
            op = ins.operands[0]
            return op.type == x86.X86_OP_IMM and not start <= (op.imm & 0xFFFFFFFF) < end
        return False

    def operands_match(self, a, b, start: int, end: int) -> bool:
        if x86.X86_GRP_CALL in a.groups or x86.X86_GRP_JUMP in a.groups:
            oa, ob = a.operands[0], b.operands[0]
            if oa.type == x86.X86_OP_IMM and ob.type == x86.X86_OP_IMM:
                ta, tb = oa.imm & 0xFFFFFFFF, ob.imm & 0xFFFFFFFF
                if start <= ta < end and ta - a.address == tb - b.address:      # inside the function
                    return True
                return bytes(a.bytes[:a.size - 4]) == bytes(b.bytes[:b.size - 4]) and \
                    self.same_target(ta, tb)
        ba, bb = bytes(a.bytes), bytes(b.bytes)
        fields = [(a.disp_offset, a.disp_size), (a.imm_offset, a.imm_size)]
        covered = set()
        for offset, size in fields:
            if offset and size == 4:
                va, vb = struct.unpack_from("<I", ba, offset)[0], struct.unpack_from("<I", bb, offset)[0]
                inside = start <= va < end and va - a.address == vb - b.address    # a label of the function
                if va != vb and not inside and not self.same_target(va, vb):
                    return False
                covered.update(range(offset, offset + 4))
        return all(ba[i] == bb[i] for i in range(len(ba)) if i not in covered)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sources", nargs="*", type=Path)
    ap.add_argument("--module", default="mhf")
    ap.add_argument("--version", default=None)
    ap.add_argument("--keep", type=Path, help="work folder to keep (objects, map, image)")
    ap.add_argument("-v", "--verbose", action="store_true", help="list the differences")
    ap.add_argument("--report", type=Path, help="write `<address> <size> <identical 1/0>` lines")
    ap.add_argument("--check", action="store_true",
                    help="fail when a function differs, unless config/<version>/<module>/unfinished.txt lists it")
    args = ap.parse_args()

    config = tomllib.loads((ROOT / "decomp.toml").read_text(encoding="utf-8"))
    version = args.version or config["versions"][0]
    module = config["modules"][args.module]
    compiler = config["compiler"]
    cl = ROOT / compiler["path"]
    tc = cl.parent.parent
    env = dict(os.environ)
    env["PATH"] = f"{cl.parent};{env['PATH']}"
    env["INCLUDE"] = f"{ROOT / 'include'};{tc / 'include'};{tc / 'sdk' / 'include'}"
    env["LIB"] = f"{tc / 'lib'};{tc / 'sdk' / 'lib'}"
    sources = [s.resolve() for s in args.sources] or sorted((ROOT / "src" / args.module).rglob("*.cpp"))
    if not sources:
        sys.exit(f"no source in src/{args.module}")
    work = args.keep.resolve() if args.keep else Path(tempfile.mkdtemp())
    work.mkdir(parents=True, exist_ok=True)
    orig_path = ROOT / "orig" / version / module["file"]
    orig = pe.load(orig_path)
    # bytes of the target known to have been changed after the build: the sources are
    # compared with the image as it was before
    patches = ROOT / "config" / version / args.module / "patches.txt"
    undone = 0
    if patches.exists():
        data = bytearray(orig_path.read_bytes())
        for line in patches.read_text(encoding="utf-8").splitlines():
            fields = line.split("#")[0].split()
            if len(fields) < 3:
                continue
            address, now, before = int(fields[0], 16), bytes.fromhex(fields[1]), bytes.fromhex(fields[2])
            offset = orig.rva_to_offset(address - orig.image_base)
            if len(now) != len(before) or data[offset:offset + len(now)] != now:
                sys.exit(f"{patches.name}: {address:08X} does not hold {fields[1]} in the target")
            data[offset:offset + len(now)] = before
            undone += 1
        (work / "unpatched.bin").write_bytes(data)
        orig = pe.load(work / "unpatched.bin")
    objects = []
    for i, src in enumerate(sources):
        obj = f"{i:03}_{src.stem}.obj"
        done = run([cl, "/nologo", "/c", "/GL", *compiler["flags"].split(), f"/Fo{obj}", src], work, env)
        if done.returncode:
            sys.exit(done.stdout + done.stderr)
        objects.append(obj)

    link = [cl.parent / "link.exe", "/nologo", "/DLL", "/NOENTRY", "/NODEFAULTLIB", "/LTCG", "/OPT:NOREF", "/OPT:NOICF",
            f"/BASE:{OUR_BASE:#x}", "/FIXED", "/MAP:out.map", "/OUT:out.dll", *objects]
    slots, symbols, stubs, unknown = import_slots(orig), {}, [], []
    known = {}          # {linker name: (address, kind)}, names that are not address names
    library = set()     # names of library code: a copy the sources generate is not compared
    unpinned = set()    # addresses marked `free`: never given a native caller
    forced = set()      # addresses marked `pinned`: always given one
    nameless = set()    # `- function <name> pinned`: no address (inlined everywhere), given one too
    for listed in ("runtime_symbols.txt", "symbols.txt"):      # the hand-written list wins
        listed = ROOT / "config" / version / args.module / listed
        if listed.exists():
            for line in listed.read_text(encoding="utf-8").splitlines():
                fields = line.split("  #")[0].split()
                if fields and fields[0] == "-":
                    nameless.add(fields[2])
                elif fields and not line.startswith("#"):
                    known[fields[2]] = (int(fields[0], 16), fields[1])
                    (library.add if listed.name == "runtime_symbols.txt" else library.discard)(fields[2])
                    if "free" in fields[3:]:
                        unpinned.add(int(fields[0], 16))
                    if "pinned" in fields[3:]:
                        forced.add(int(fields[0], 16))

    def original_address(name: str):
        m = ADDR_NAME.match(name)
        if m:
            return int(m.group(1), 16)
        return known[name][0] if name in known else None
    base_link = list(link)
    wanted = set()
    while True:                               # the linker names missing symbols in several rounds
        link = list(base_link)
        symbols, stubs, unknown = {}, [], []
        for name in sorted(wanted):
            m = ADDR_NAME.match(name)
            imported = re.match(r"^__imp__?(.+?)(?:@\d+)?$", name)
            if name in known:
                if known[name][1] == "function":
                    stubs.append(name)
                else:
                    symbols[name] = known[name][0]
            elif m and IS_FUNCTION.match(name):
                stubs.append(name)
            elif m:
                symbols[name] = int(m.group(1), 16)
            elif imported and imported.group(1) in slots:
                symbols[name] = slots[imported.group(1)]
            else:
                unknown.append(name)
        stubs.extend(unknown)        # no original address: anything that refers to them differs
        if symbols:
            (work / "absolute.obj").write_bytes(absolute_object(symbols))
            link.append("absolute.obj")
        if stubs:
            (work / "stubs.obj").write_bytes(stub_object(stubs))
            link.append("stubs.obj")
        done = run(link, work, env)
        missing = set(UNRESOLVED.findall(done.stdout)) - wanted
        if not missing:
            if done.returncode:
                sys.exit(done.stdout + done.stderr)
            break
        wanted |= missing
    # functions the original also uses from code the sources lack: link again with
    # their address taken by a native object
    defined, extra = {}, set()
    for name, address, is_function, owner in MAP_LINE.findall((work / "out.map").read_text(errors="replace")):
        if is_function and name in nameless and owner not in ("stubs.obj", "<absolute>"):
            extra.add(name)
        if is_function and owner not in ("stubs.obj", "<absolute>") and original_address(name) is not None:
            defined[original_address(name)] = name
    pinned = (outside_users(orig, functions.Code(orig), sorted(defined)) - unpinned) | (forced & set(defined))
    if pinned or extra:
        (work / "pins.obj").write_bytes(pin_object([defined[a] for a in sorted(pinned)] + sorted(extra)))
        link.append("pins.obj")
        third = run(link, work, env)
        if third.returncode:
            sys.exit(third.stdout + third.stderr)
    free = sorted(set(defined) - pinned)

    ours = pe.load(work / "out.dll")
    names = {}
    ours_functions = []
    for name, address, is_function, owner in MAP_LINE.findall((work / "out.map").read_text(errors="replace")):
        va = int(address, 16)
        if ours.image_base <= va < ours.image_base + ours.size_of_image:
            names.setdefault(va, name)
            if is_function and owner != "stubs.obj" and original_address(name) is not None \
                    and name not in library and (name in known or IS_FUNCTION.match(name)):
                ours_functions.append((original_address(name), va, f"func_{original_address(name):08X}" if ADDR_NAME.match(name)
                                       else f"{original_address(name):08X} {name}"))

    unfinished = set()
    listed = ROOT / "config" / version / args.module / "unfinished.txt"
    if listed.exists():
        unfinished = {int(line.split("#")[0], 16) for line in listed.read_text(encoding="utf-8").splitlines()
                      if line.split("#")[0].strip()}
    comparison = Comparison(ours, orig, names, known)
    good, matched, lines, surprises = 0, 0, [], []
    for orig_va, our_va, name in sorted(ours_functions):
        diffs, size = comparison.function(our_va, orig_va)
        lines.append(f"{orig_va:08X} {size:#x} {0 if diffs else 1}")
        if not diffs:
            good += 1
            matched += size
            print(f"{name}: identical ({size:#x} bytes)")
            if orig_va in unfinished:
                surprises.append(f"{name} is identical but listed in unfinished.txt")
        else:
            print(f"{name}: {len(diffs)} instructions differ" + (" (unfinished)" if orig_va in unfinished else ""))
            if orig_va not in unfinished:
                surprises.append(f"{name} differs")
            if args.verbose:
                for line in diffs[:40]:
                    print(f"    {line}")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    if unknown:
        print(f"{len(unknown)} symbols with no original address" + (":" if args.verbose else " (-v lists them)"))
        if args.verbose:
            print("    " + "\n    ".join(unknown))
    if args.verbose and comparison.statics:
        print("variables without a public name, paired by their uses: " +
              ", ".join(f"{v:08X}" for v in sorted(comparison.statics.values())))
    if args.verbose and comparison.unnamed:
        print("symbols the original reaches at these addresses (candidates for symbols.txt, to check):")
        for name, where in sorted(comparison.unnamed.items(), key=lambda item: min(item[1])):
            print("    " + " ".join(f"{a:08X}" for a in sorted(where)) + f" {name}")
    if args.verbose and free:
        print("only used by the sources (the linker is free to change how they are called): "
              + ", ".join(f"{a:08X}" for a in free))
    if undone:
        print(f"{undone} patches of the target undone before comparing ({patches.name})")
    print(f"{good}/{len(ours_functions)} identical, {matched} bytes")
    if args.check and surprises:
        sys.exit("\n".join(surprises))


if __name__ == "__main__":
    main()
