#!/usr/bin/env python3
"""Build a portable Visual C++ 2010 SP1 x86 toolchain folder from the installation
media, without installing anything (Windows only: reads the installer database
through msi.dll and unpacks with 7-Zip).

    python tools/msvc10_extract.py <VS2010 media root> <SP1 media root> <out>

`<VS2010 media root>`: a folder or mounted drive holding `vs_setup.msi` and its
`cab*.cab` files. `<SP1 media root>`: a folder or mounted drive holding
`VC10sp1-KB983509-x86.msp` and `VS10sp1-KB983509.msp`. The media are the user's
own; nothing is downloaded.

Result in `<out>`:

    bin/            cl.exe, c1.dll, c1xx.dll, c2.dll, link.exe, ml.exe, ... (x86 host
                    and target), with mspdb100.dll and its companions beside them
    include/  lib/  Visual C++ headers and x86 libraries
    crt/src/        C runtime sources
    sdk/include/  sdk/lib/   Windows SDK v7.0A headers and x86 libraries

A file is placed where the installer database says it is installed. The service
pack replaces the files it carries under the same installer key; headers it adds
under a key of the form `F_<name>_for_inc` go to `include/<name>`.
"""

import argparse
import ctypes
import re
import shutil
import subprocess
import sys
import tempfile
from ctypes import wintypes
from pathlib import Path

VS = "SourceDir\\Program Files\\Microsoft Visual Studio 10.0\\"
SDK = "SourceDir\\Program Files\\Microsoft SDKs\\Windows\\v7.0A\\"
IDE_FILES = {"mspdb100.dll", "msobj100.dll", "mspdbcore.dll", "mspdbsrv.exe"}
SP1_PATCHES = ["VC10sp1-KB983509-x86.msp", "VS10sp1-KB983509.msp"]
SEVEN_ZIP = [r"C:\Program Files\7-Zip\7z.exe", "7z"]


def msi_rows(db_path: str, sql: str, ncol: int) -> list:
    msi = ctypes.WinDLL("msi")
    handle = ctypes.c_ulong
    msi.MsiOpenDatabaseW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.POINTER(handle)]
    db, view = handle(), handle()
    if msi.MsiOpenDatabaseW(db_path, None, ctypes.byref(db)):
        sys.exit(f"{db_path}: cannot open the installer database")
    if msi.MsiDatabaseOpenViewW(db, sql, ctypes.byref(view)):
        sys.exit(f"{db_path}: query failed: {sql}")
    msi.MsiViewExecute(view, 0)
    rows = []
    while True:
        rec = handle()
        if msi.MsiViewFetch(view, ctypes.byref(rec)):
            break
        row = []
        for i in range(1, ncol + 1):
            size = wintypes.DWORD(0)
            msi.MsiRecordGetStringW(rec, i, "", ctypes.byref(size))
            buf = ctypes.create_unicode_buffer(size.value + 1)
            size = wintypes.DWORD(size.value + 1)
            msi.MsiRecordGetStringW(rec, i, buf, ctypes.byref(size))
            row.append(buf.value)
        rows.append(row)
        msi.MsiCloseHandle(rec)
    msi.MsiCloseHandle(view)
    msi.MsiCloseHandle(db)
    return rows


def long_name(name: str) -> str:
    """`short|long` and `target:source` forms of the installer's name columns."""
    return name.split(":")[0].split("|")[-1]


def install_paths(msi_path: str) -> dict:
    """{file key: install path} from the File, Component and Directory tables."""
    dirs = {d: (p, long_name(n)) for d, p, n in
            msi_rows(msi_path, "SELECT `Directory`,`Directory_Parent`,`DefaultDir` FROM `Directory`", 3)}
    comps = dict(msi_rows(msi_path, "SELECT `Component`,`Directory_` FROM `Component`", 2))

    def path(d: str, depth: int = 0) -> str:
        if d not in dirs or depth > 64:
            return d
        parent, name = dirs[d]
        if not parent or parent == d:
            return name
        base = path(parent, depth + 1)
        return base if name == "." else base + "\\" + name

    return {key: path(comps.get(comp, "")) + "\\" + long_name(name) for key, name, comp in
            msi_rows(msi_path, "SELECT `File`,`FileName`,`Component_` FROM `File`", 3)}


def destination(path: str) -> str | None:
    """Where an installed file goes in the toolchain folder, or None to skip it."""
    if path.startswith(VS):
        rel = path[len(VS):]
        low = rel.lower()
        if low.startswith("vc\\bin\\"):
            sub = rel[7:]
            if "\\" in sub and not sub.lower().startswith("1033\\"):
                return None          # cross compilers, other languages
            return "bin\\" + sub
        if low.startswith("vc\\include\\"):
            return "include\\" + rel[11:]
        if low.startswith("vc\\lib\\"):
            sub = rel[7:]
            return None if "\\" in sub else "lib\\" + sub
        if low.startswith("vc\\crt\\src\\"):
            return "crt\\src\\" + rel[11:]
        if low.startswith("common7\\ide\\") and rel[12:].lower() in IDE_FILES:
            return "bin\\" + rel[12:]
        return None
    if path.startswith(SDK):
        rel = path[len(SDK):]
        low = rel.lower()
        if low.startswith("include\\"):
            return "sdk\\include\\" + rel[8:]
        if low.startswith("lib\\"):
            sub = rel[4:]
            return None if "\\" in sub else "sdk\\lib\\" + sub
    return None


def seven_zip() -> str:
    for candidate in SEVEN_ZIP:
        if shutil.which(candidate) or Path(candidate).is_file():
            return candidate
    sys.exit("7-Zip not found")


def unpack(archive: Path, wanted: dict, out: Path, tmp: Path) -> int:
    """Extract the entries of `archive` named in `wanted` ({entry: destination})."""
    listing = subprocess.run([seven_zip(), "l", "-slt", str(archive)], capture_output=True,
                             text=True, errors="replace").stdout
    present = [m for m in re.findall(r"^Path = (.+)$", listing, re.M) if m in wanted]
    if not present:
        return 0
    work = tmp / archive.name
    work.mkdir()
    names = work / "names.txt"
    names.write_text("\n".join(present), encoding="utf-8")
    files = work / "files"
    done = subprocess.run([seven_zip(), "e", str(archive), f"-o{files}", f"-i@{names}", "-y"],
                          capture_output=True, text=True, errors="replace")
    if done.returncode:
        sys.exit(f"{archive}: 7-Zip failed\n{done.stdout[-2000:]}")
    count = 0
    for entry in present:
        src = files / entry
        if not src.is_file():
            sys.exit(f"{archive}: {entry} was not extracted")
        dst = out / wanted[entry]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        src.chmod(0o666)             # the media mark files read-only
        count += 1
    shutil.rmtree(work)
    return count


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("media", type=Path, help="Visual Studio 2010 media root (vs_setup.msi)")
    ap.add_argument("sp1", type=Path, help="Service Pack 1 media root (the .msp files)")
    ap.add_argument("out", type=Path)
    args = ap.parse_args()

    paths = install_paths(str(args.media / "vs_setup.msi"))
    wanted = {}
    for key, path in paths.items():
        dest = destination(path)
        if dest:
            wanted[key] = dest
    print(f"{len(wanted)} files of the base product selected")

    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        total = 0
        for cab in sorted(args.media.glob("cab*.cab")):
            total += unpack(cab, wanted, args.out, tmp)
        print(f"{total} files extracted from the base product")
        if total != len(wanted):
            print(f"warning: {len(wanted) - total} selected files were not found in the cabinets")

        for name in SP1_PATCHES:
            patch = args.sp1 / name
            if not patch.is_file():
                sys.exit(f"{patch} is missing")
            listing = subprocess.run([seven_zip(), "l", "-slt", str(patch)], capture_output=True,
                                     text=True, errors="replace").stdout
            sp1_wanted = dict(wanted)
            for entry in re.findall(r"^Path = (.+)$", listing, re.M):
                added = re.fullmatch(r"F_(.+)_for_inc", entry)
                if added:
                    sp1_wanted[entry] = "include\\" + added.group(1)
            print(f"{unpack(patch, sp1_wanted, args.out, tmp)} files replaced or added from {name}")


if __name__ == "__main__":
    main()
