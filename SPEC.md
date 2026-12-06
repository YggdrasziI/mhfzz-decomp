# Monster Hunter Frontier ZZ (PC) decompilation — specification

## Goal

Rebuild the Windows client of Monster Hunter Frontier Z Zenith from C/C++ source
written from scratch so that, compiled with the original compiler and flags, it
produces game binaries identical byte for byte to the target files below.

Out of scope: a port, game assets, any redistribution of game files, the game
server (no official server binary is known to exist publicly: nothing to match).

## Versions

| Version | Release | Status |
|---|---|---|
| `zz` | Monster Hunter Frontier Z Zenith, final client: PE timestamps 2019-09-02 | active |

## Target

Four PE images. All are **unpacked dumps** of protected files, not the files the
publisher shipped (`notes/PE.md`): the target of this project is these exact
dumps, identified by their SHA-1. Every value below is printed by
`tools/pe/pe_info.py`.

| Item | `mhf.exe` | `mhl.dll` | `mhfo-hd.dll` | `mhfo.dll` |
|---|---|---|---|---|
| Size (bytes) | 944624 | 3041280 | 29666816 | 29722624 |
| SHA-1 | `7afcd4eec23c4e5dc8e9e1ee2eedf2571c8810f2` | `767a01be74fa9efd4b032b9056b96a6e0e080213` | `f67b924e052a6c3bc7d91a0f93d064595e6bca03` | `74a435452252b9133adabf19ecc1244d7b188305` |
| Format | PE32, i386 (0x14C) | same, DLL | same, DLL | same, DLL |
| Timestamp (UTC) | 2019-09-02 20:05:33 | 2019-09-02 20:05:41 | 2019-09-02 19:53:59 | 2019-09-02 20:05:26 |
| Linker version field | 10.0 | 10.0 | 10.0 | 10.0 |
| Image base | 0x400000 | 0x10000000 | 0x10000000 | 0x10000000 |
| Entry RVA | 0x8B8C | 0x3F543 | 0x15B1DA7 | 0x15BC5B7 |
| `.text` (RVA 0x1000) raw size | 0x39000 | 0x55E00 | 0x15D0400 | 0x15DB200 |
| Base relocations | none | 12321 | 695794 | 689675 |
| Exports | `NvOptimusEnablement` | `mhLaunchDLL_Main` | `DLL_SetWindowHn`, `mhDLL_Main`, `mhDLL_ToolMain` | `mhDLL_Main` |
| Imports | 7 libraries, 205 functions | 16 libraries, 320 functions | 19 libraries, 308 functions (`d3d9`, `d3dx9_43`) | 18 libraries, 283 functions (`d3d8`) |
| PDB path (debug directory) | `C:\mhf-jpn\trunk\develop\mhf.pdb` | none | `C:\mhf-jpn\trunk\develop\mhfo-hd.pdb` | `C:\mhf-jpn\trunk\develop\mhfo.pdb` |
| Header checksum | equal to the computed one | equal | different | different |

No PDB, map file or symbol table is available for these files.

`mhf.exe` is the first target: the smallest image, and the one with the fewest
objects compiled with whole-program optimisation (`notes/COMPILER.md`).

## Toolchain

- Python tools of this repository (`tools/pe/`): PE reader, inventory, split, image.
- Shared tools (`tools/common`, a git submodule): SHA-1 check, report gate, progress
  badges, trace guard.
- Compiler: Visual C++ 2010 SP1 (`cl.exe` 16.00.40219.01, `link.exe`
  10.00.40219.01), the tool build the Rich headers name. `/GL /O1 /Oi /Oy- /EHsc` with
  `link /LTCG` reproduces 24 functions of `mhf.exe`; the other modules are
  not probed. `tools/msvc10_extract.py` builds a portable
  toolchain folder (`build/compilers/msvc10sp1/`) from the user's own Visual Studio
  2010 and Service Pack 1 media, without installing them. Evidence and probes:
  `notes/COMPILER.md`.
- Planned, not in place: objdiff for COFF objects, a delinker for the target objects.

## Build pipeline

1. `tools/pe/split.py` cuts an image of `orig/zz/` into pieces: headers, the raw data
   of each section, the overlay (`build/zz/split/<module>/`).
2. `tools/pe/image.py` lays the pieces back at their file offsets
   (`build/zz/<file>`).
3. `tools/common/sha1.py` checks the four images against `config/zz/build.sha1`.

This proves the pipeline and the gate, nothing about the code: no unit is compiled
yet. A compiled unit will replace its bytes inside its section's piece.

## Acceptance criteria

- Every build ends with `build/zz/<file>: OK` for the four files (`ninja`), locally
  and in CI.
- A unit is matching only when every function and data item of it is identical to
  the original bytes and the build still matches.
- A split that builds proves the bytes, not the translation unit: a unit boundary is
  proven only once the unit is decompiled and matches (`notes/SPLITS.md`).
- Every name, compiler fact or structure layout rests on evidence (strings with their
  address, import/export tables, library signatures, a diff, a build result).
  Without evidence it is labelled a hypothesis.
- Names from other builds of the game or from community projects are hints until
  the code confirms them; their source is logged in `notes/PROVENANCE.md`.
- Reused code or data from another project is logged with its commit and license in
  `notes/PROVENANCE.md`.

## Naming conventions

- Addresses are virtual addresses (image base + RVA) of the module.
- Unknown functions: `func_<address>`; unknown data: `D_<address>`.
- Exports and imports keep the names of the export and import tables.
- Units: `src/<module>/unit_<start address>.c` (or `.cpp`) until a source path is
  proven.
- Code, comments, notes and commit messages are in English.

## Repository layout

```
README.md SPEC.md LICENSE
decomp.toml               settings read by the tools: versions, modules
config/zz/                build.sha1
orig/zz/                  the four game binaries (git-ignored)
build/                    build output (git-ignored)
src/  include/            sources and headers
tools/                    configure.py, requirements.txt
tools/pe/                 PE reader, inventory, split, image
tools/common/             shared tools (git submodule)
notes/                    reference documentation
.github/workflows/        CI: rebuild and check the images in a private image
```
