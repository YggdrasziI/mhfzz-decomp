"""Reader for 32-bit PE images (PE32, i386): headers, sections, data directories,
Rich header, imports, exports, base relocations, debug directory.

Only reads what the build and the inventory need; nothing is guessed: a field the
file does not hold is None or an empty list.
"""

import struct
from dataclasses import dataclass, field
from pathlib import Path

DIRECTORY_NAMES = [
    "export", "import", "resource", "exception", "security", "basereloc", "debug",
    "architecture", "globalptr", "tls", "load_config", "bound_import", "iat",
    "delay_import", "com_descriptor", "reserved",
]

SCN_CODE = 0x20
SCN_INITIALIZED_DATA = 0x40
SCN_UNINITIALIZED_DATA = 0x80
SCN_MEM_EXECUTE = 0x20000000
SCN_MEM_READ = 0x40000000
SCN_MEM_WRITE = 0x80000000


@dataclass
class Section:
    index: int
    name: str
    vsize: int
    rva: int
    raw_size: int
    raw_offset: int
    flags: int

    def perms(self) -> str:
        return ("r" if self.flags & SCN_MEM_READ else "-") + \
               ("w" if self.flags & SCN_MEM_WRITE else "-") + \
               ("x" if self.flags & SCN_MEM_EXECUTE else "-")

    def label(self) -> str:
        """Section name, or `sec<index>` when the header holds no name."""
        return self.name or f"sec{self.index}"


@dataclass
class RichEntry:
    product: int
    build: int
    count: int


@dataclass
class Image:
    path: Path
    data: bytes
    e_lfanew: int = 0
    machine: int = 0
    timestamp: int = 0
    characteristics: int = 0
    magic: int = 0
    linker: tuple = (0, 0)
    entry_rva: int = 0
    image_base: int = 0
    section_align: int = 0
    file_align: int = 0
    os_version: tuple = (0, 0)
    subsystem_version: tuple = (0, 0)
    size_of_image: int = 0
    size_of_headers: int = 0
    checksum: int = 0
    checksum_offset: int = 0
    subsystem: int = 0
    dll_characteristics: int = 0
    directories: list = field(default_factory=list)   # [(name, rva, size)]
    sections: list = field(default_factory=list)
    rich: list = field(default_factory=list)
    rich_key: int | None = None

    # -- addresses ---------------------------------------------------------

    def section_of_rva(self, rva: int) -> Section | None:
        for s in self.sections:
            if s.rva <= rva < s.rva + max(s.vsize, s.raw_size):
                return s
        return None

    def rva_to_offset(self, rva: int) -> int | None:
        if rva < self.size_of_headers:
            return rva
        s = self.section_of_rva(rva)
        if s is None or rva - s.rva >= s.raw_size:
            return None
        return s.raw_offset + rva - s.rva

    def read_rva(self, rva: int, size: int) -> bytes:
        off = self.rva_to_offset(rva)
        if off is None:
            return b""
        return self.data[off:off + size]

    def cstring(self, rva: int) -> str:
        off = self.rva_to_offset(rva)
        if off is None:
            return ""
        end = self.data.index(b"\0", off)
        return self.data[off:end].decode("latin-1")

    def directory(self, name: str) -> tuple:
        for n, rva, size in self.directories:
            if n == name:
                return rva, size
        return 0, 0

    def end_of_sections(self) -> int:
        """File offset just after the last raw section data (start of the overlay)."""
        ends = [s.raw_offset + s.raw_size for s in self.sections if s.raw_size]
        return max(ends + [self.size_of_headers])

    # -- tables ------------------------------------------------------------

    def computed_checksum(self) -> int:
        """The PE checksum the headers should hold (as CheckSumMappedFile)."""
        data = self.data
        total = 0
        limit = len(data) & ~1
        for off in range(0, limit, 2):
            if off in (self.checksum_offset, self.checksum_offset + 2):
                continue
            total += data[off] | (data[off + 1] << 8)
            total = (total & 0xFFFF) + (total >> 16)
        if len(data) & 1:
            total += data[-1]
            total = (total & 0xFFFF) + (total >> 16)
        total = (total & 0xFFFF) + (total >> 16)
        return total + len(data)

    def imports(self) -> list:
        """[(dll, [name or '#ordinal', ...])] from the import directory."""
        rva, size = self.directory("import")
        out = []
        if not rva:
            return out
        while True:
            raw = self.read_rva(rva, 20)
            if len(raw) < 20:
                break
            ilt, _, _, name_rva, iat = struct.unpack("<5I", raw)
            if not name_rva and not iat:
                break
            names = []
            thunk = ilt or iat
            while True:
                t = self.read_rva(thunk, 4)
                if len(t) < 4:
                    break
                (v,) = struct.unpack("<I", t)
                if not v:
                    break
                names.append(f"#{v & 0xFFFF}" if v & 0x80000000 else self.cstring(v + 2))
                thunk += 4
            out.append((self.cstring(name_rva), names))
            rva += 20
        return out

    def exports(self) -> tuple:
        """(dll name, [(ordinal, rva, name or '')])."""
        rva, size = self.directory("export")
        if not rva:
            return "", []
        raw = self.read_rva(rva, 40)
        if len(raw) < 40:
            return "", []
        (_, _, _, _, name_rva, base, nfunc, nname, funcs, names, ords) = struct.unpack("<IIHHIIIIIII", raw)
        by_index = {}
        for i in range(nname):
            (n,) = struct.unpack("<I", self.read_rva(names + 4 * i, 4))
            (o,) = struct.unpack("<H", self.read_rva(ords + 2 * i, 2))
            by_index[o] = self.cstring(n)
        out = []
        for i in range(nfunc):
            (f,) = struct.unpack("<I", self.read_rva(funcs + 4 * i, 4))
            if f:
                out.append((base + i, f, by_index.get(i, "")))
        return self.cstring(name_rva), out

    def relocations(self) -> list:
        """[(rva, type)] of the base relocation table (type 3 = HIGHLOW)."""
        rva, size = self.directory("basereloc")
        out = []
        off = self.rva_to_offset(rva) if rva else None
        if off is None:
            return out
        end = off + size
        while off + 8 <= end:
            page, block = struct.unpack_from("<II", self.data, off)
            if block < 8:
                break
            for i in range((block - 8) // 2):
                (e,) = struct.unpack_from("<H", self.data, off + 8 + 2 * i)
                if e >> 12:
                    out.append((page + (e & 0xFFF), e >> 12))
            off += block
        return out

    def debug_entries(self) -> list:
        """[(type, timestamp, size, rva, file offset, pdb path or '')]."""
        rva, size = self.directory("debug")
        out = []
        for i in range(size // 28):
            raw = self.read_rva(rva + 28 * i, 28)
            if len(raw) < 28:
                break
            _, stamp, _, _, typ, dsize, drva, doff = struct.unpack("<IIHHIIII", raw)
            pdb = ""
            blob = self.data[doff:doff + dsize]
            if typ == 2 and blob[:4] == b"RSDS":
                pdb = blob[24:].split(b"\0")[0].decode("latin-1")
            out.append((typ, stamp, dsize, drva, doff, pdb))
        return out


def parse_rich(data: bytes, e_lfanew: int) -> tuple:
    """([RichEntry], xor key) of the Rich header between the DOS stub and `PE`."""
    end = data.find(b"Rich", 0x80, e_lfanew)
    if end < 0:
        return [], None
    (key,) = struct.unpack_from("<I", data, end + 4)
    start = None
    for off in range(end - 4, 0x3C, -4):
        if struct.unpack_from("<I", data, off)[0] ^ key == 0x536E6144:  # "DanS"
            start = off
            break
    if start is None:
        return [], key
    entries = []
    for off in range(start + 16, end, 8):
        a, b = struct.unpack_from("<II", data, off)
        a ^= key
        b ^= key
        entries.append(RichEntry(product=a >> 16, build=a & 0xFFFF, count=b))
    return entries, key


def load(path) -> Image:
    path = Path(path)
    data = path.read_bytes()
    if data[:2] != b"MZ":
        raise ValueError(f"{path}: no MZ header")
    (e_lfanew,) = struct.unpack_from("<I", data, 0x3C)
    if data[e_lfanew:e_lfanew + 4] != b"PE\0\0":
        raise ValueError(f"{path}: no PE signature")
    img = Image(path=path, data=data, e_lfanew=e_lfanew)
    coff = e_lfanew + 4
    img.machine, nsec, img.timestamp, _, _, opt_size, img.characteristics = \
        struct.unpack_from("<HHIIIHH", data, coff)
    opt = coff + 20
    (img.magic,) = struct.unpack_from("<H", data, opt)
    if img.magic != 0x10B:
        raise ValueError(f"{path}: not a PE32 image (magic {img.magic:#x})")
    img.linker = struct.unpack_from("<BB", data, opt + 2)
    (img.entry_rva,) = struct.unpack_from("<I", data, opt + 16)
    img.image_base, img.section_align, img.file_align = struct.unpack_from("<III", data, opt + 28)
    img.os_version = struct.unpack_from("<HH", data, opt + 40)
    img.subsystem_version = struct.unpack_from("<HH", data, opt + 48)
    img.size_of_image, img.size_of_headers, img.checksum = struct.unpack_from("<III", data, opt + 56)
    img.checksum_offset = opt + 64
    img.subsystem, img.dll_characteristics = struct.unpack_from("<HH", data, opt + 68)
    (ndir,) = struct.unpack_from("<I", data, opt + 92)
    for i in range(min(ndir, 16)):
        rva, size = struct.unpack_from("<II", data, opt + 96 + 8 * i)
        img.directories.append((DIRECTORY_NAMES[i], rva, size))
    table = opt + opt_size
    for i in range(nsec):
        raw = data[table + 40 * i:table + 40 * i + 40]
        name = raw[:8].rstrip(b"\0").decode("latin-1")
        vsize, rva, raw_size, raw_offset = struct.unpack_from("<IIII", raw, 8)
        (flags,) = struct.unpack_from("<I", raw, 36)
        img.sections.append(Section(i, name, vsize, rva, raw_size, raw_offset, flags))
    img.rich, img.rich_key = parse_rich(data, e_lfanew)
    return img
