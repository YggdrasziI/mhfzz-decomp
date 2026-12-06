# PE layout and packer traces

Everything here is printed by `python tools/pe/pe_info.py orig/zz/<file> --entropy`
unless another source is named.

## The targets are unpacked dumps

The four files are not the files the publisher shipped. Traces of an unpacking tool,
present in all four:

- every section is readable, writable and executable (flags `0xE0000060`,
  `0xE0000040`, `0xF0000040`), `.text` included;
- one or more sections have an empty name (shown as `sec<index>`);
- `.edata` and `.idata` are the last sections of the file, and the IAT directory is
  empty: the import tables were rebuilt;
- the entry point is inside `.text` and the entropy of `.text` is 6.7-6.8 (plain
  code, not packed data).

Per file:

- `mhf.exe`: the security directory points to file offset 0xE4C00, inside the raw
  data of `.idata`, where there is import name text. The signature blob it describes
  (0x19F0 bytes, `WIN_CERTIFICATE` revision 0x200, type 2) is at 0xE5000, the
  overlay. That blob is **not the publisher's signature**: its certificate is
  self-signed with the name `ZeruLight` (a community server project), valid from
  2022-07-30. The file was signed again by the community after unpacking; the header
  checksum, equal to the computed one, was written then.
- `mhl.dll`: header checksum equal to the computed one; no debug directory.
- `mhfo-hd.dll`, `mhfo.dll`: the header checksum differs from the computed one.
- `mhfo.dll` has a `.stolen` section (0x200 raw bytes, 57 of them not zero) holding
  code that starts with `push -1; push eax; sub eax, eax; mov eax, fs:[eax]`: the
  beginning of a structured-exception prologue. Reading (hypothesis): bytes a
  protector had removed from a function start and that the unpacker put back in a
  section of its own.

Which protector and which unpacking tool: not established from the files (no
protector name string was found in `mhf.exe`). Community sources name ASProtect
(`notes/REFERENCES.md`); that is their statement, not a finding of this project.
`mhf.exe` holds the string `GameGuard Error!` at file offset 0x3CFAC.

## Community changes inside the targets

Compared byte for byte with a second community copy of the same client (2026-12-06):

- `mhf.exe`: identical (both carry the community signature above).
- `mhl.dll`: the publisher's `http://etc.mh-frontier.jp/serverlist.xml` is still in
  the file (0x1005A1B0) beside the community URLs below. 94 bytes differ, all in three URL strings of `.data` (0x1005A2CB,
  0x1005AA3B, 0x1005AA67). The target holds `http://zerulight.cc/serverlist.xml` and
  `http://zerulight.cc/launcher/en/` (twice); the other copy holds another host in
  the same places, with the target's header checksum left unchanged. Both hosts are
  community servers: these three strings are **not the publisher's**, and the
  original text is unknown.
- `mhfo-hd.dll` and `mhfo.dll`: 3 bytes differ, at the start of one function
  (0x1046D9C0 and 0x10453850). The target has `53 56 57` (`push ebx; push esi;
  push edi`), the other copy `31 C0 C3` (`xor eax, eax; ret`): a patch of the other
  copy; the target keeps the function's code.

So the target DLLs are an earlier state than that copy, but not the unpacker's
output either: their header checksums do not match (above), and `mhl.dll` carries
community URLs. What else was changed in them (a translation patch is likely:
hypothesis) is not known; a difference found later between compiled code and the
target in data or strings may be such a change, to be logged here.

Consequences:

- A byte-for-byte target needs a fixed file: these dumps, by SHA-1. Another dump of
  the same build can differ in the rebuilt parts (import tables, section headers,
  checksum).
- The section headers, the import tables and the `.stolen` section were not written
  by the original linker. A real link cannot reproduce them; they stay copied from
  the original until a transformation that reproduces them exists.
- Code and data inside `.text`, `.data` and the read-only data come from the
  original link, as far as the unpacking restored them. Open question: whether
  relocated addresses or import calls differ from the shipped file.

## Sections

`mhf.exe` (image base 0x400000, no base relocations):

| # | Name | RVA | Virtual size | File offset | Raw size | Contents |
|---|---|---|---|---|---|---|
| 0 | `.text` | 0x1000 | 0x39000 | 0x400 | 0x39000 | code; entry 0x408B8C |
| 1 | `.data` | 0x3A000 | 0x7000 | 0x39400 | 0x6C00 | holds the debug directory (0x43A3C0) |
| 2 | (none) | 0x41000 | 0xA000 | 0x40000 | 0x4400 | starts with a pointer and `.?AVerror_category@std@@` (a C++ type descriptor) |
| 3 | `.rsrc` | 0x4B000 | 0x9F854 | 0x44400 | 0x9FA00 | resources |
| 4 | `.edata` | 0xEB000 | 0x1000 | 0xE3E00 | 0x200 | export `NvOptimusEnablement` (0x444EE4) |
| 5 | `.idata` | 0xEC000 | 0x1000 | 0xE4000 | 0x1000 | rebuilt imports |
| | overlay | | | 0xE5000 | 0x19F0 | signature blob |

The entry point starts with `call` / `jmp` (`E8 86 88 00 00 E9 89 FE FF FF`), the
shape of the Visual C++ runtime start-up (security cookie initialisation, then the
start-up routine); not yet confirmed by a library signature.

The other three files: run `pe_info.py`. Their base relocation tables
(`mhl.dll` 12321 entries, `mhfo-hd.dll` 695794, `mhfo.dll` 689675, all of type
HIGHLOW) are in an unnamed section; they give every absolute address stored in the
image, which a delinker needs. `mhf.exe` has none: absolute addresses in its code
have to be found by disassembly.

## Imports and exports

| File | Exports | Notable imports |
|---|---|---|
| `mhf.exe` | `NvOptimusEnablement` (data) | `kernel32` 135, `user32` 24, `ADVAPI32` 22, `GDI32` 11, `ws2_32` 9 |
| `mhl.dll` | `mhLaunchDLL_Main` | `USER32` 89, `ws2_32` 24, `ole32` 14, `oleaut32` 11, `d3d8`, `dinput8` |
| `mhfo-hd.dll` | `DLL_SetWindowHn`, `mhDLL_Main`, `mhDLL_ToolMain` | `d3d9`, `d3dx9_43` 28, `dsound`, `dinput8`, `ogg` 17, `vorbis` 17, `gdiplus` 8, `ws2_32` 21 |
| `mhfo.dll` | `mhDLL_Main` | `d3d8`, `dsound`, `dinput8`, `ogg` 17, `vorbis` 17, `gdiplus` 8, `ws2_32` 21 |

## Suspected patches in the `mhf.exe` dump

Hypotheses, from the code only (no unpatched copy to compare with):

- **0x40279F, WinMain**: `mov eax, 1` (5 bytes) followed by `test eax, eax; je`. A
  compiler folds such a test; a 5-byte `call` whose result is tested fits the place.
  The function at 0x405E60 (start of the library whose messages are titled
  "GameGuard Error!", returns 1 on success) has no caller in the image and is the
  only candidate found. Supporting fact: with a call there, WinMain's locals come out
  in the original order in the frame; with inline assembly returning 1 they do not
  (`notes/COMPILER.md`). Not explained by it: the start of WinMain then keeps the
  command line in a register where the target copies it to the stack.
- **0x405FC3, in 0x405E60**: `ja` (0x77) after `test eax, eax`, where the sources give
  `je` (0x74) for `if (text != NULL) { message; return 0; } return 1;` and `jne` for
  the opposite test; the rest of the function is identical. As written in the
  target, a failure shows no message and returns 1.

If these are patches, the target cannot come out of a compiler at these bytes: the
comparison will need a list of known patched bytes.

Checked against other copies (2026-12-06): the `mhf.exe` of three more community
packs (two "Renewal" packs and a French all-in-one client) has the same SHA-1 as the
target, so none of them is an unpatched copy. The retail installer of the first
season (ISO of 2007-09-07) holds an official `mhf.exe` (317952 bytes, timestamp
2007-09-03, linker 8.0), but it is protected on disk (entry point at the start of an
unnamed first section, ten imports): nothing can be read from it statically, and it
is another build with another compiler.
