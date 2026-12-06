# Compiler

Status (2026-12-06): Visual C++ 2010 SP1 (`cl.exe` 16.00.40219.01, `link.exe`
10.00.40219.01) with `/GL /O1 /Oi /Oy- /EHsc` and `link /LTCG` reproduces 24
functions of `mhf.exe` ("Flags of the launcher" below; the first four by the
"Probes"). Proven on those four functions of the
launcher only: nothing is known yet about the flags of `mhl.dll` and the game DLLs,
nor about exception handling or floating-point flags. `/GS` is on.

## Flags of the launcher

`/GL /O1 /Oi /Oy- /EHsc`, C++ sources, functions with **C++ linkage**:

- `/Oi`: `operator<<(ostream&, const char*)` at 0x4056E4 has `strlen` inline; with
  `/O1` alone it is a call. `memset` stays a call in both.
- `/EHsc` and C++ linkage: 0x402242 has an exception frame (`__EH_prolog3_GS`,
  states 0 and 1 for its two `std::ostringstream`). Declared `extern "C"` it gets
  none, since `/EHsc` takes C functions as never throwing; so the launcher's own
  functions are C++ functions. The address names keep working (`?func_00402242@@YAHH@Z`).
- WinMain has no exception frame although it holds a stream too, in the original and
  in ours.
- **Register arguments reach variadic functions too**: 0x402B70 (`window`, `font`,
  `color`, `format`, `...`) gets its two first arguments in `ecx` and `edx`; the
  plain C++ source gives that with all callers in the link.
- **C functions and exception frames**: 0x405E60 holds a static object with a
  constructor and has no exception frame. Its constructor only calls a function of
  the library at 0x4215A0-0x4219B0: declared `extern "C"`, that function cannot
  throw under `/EHsc`, and the frame goes away. So that library is C for the launcher.
- **Inline members with a copy out of line**: the wrapper class of unit 0x405D89 has
  its members defined in the class; each is expanded in its callers and still has
  its own copy (0x405D89 to 0x405DB9), the constructor's with `this` and its
  argument replaced by their only values.
- **Template code is launcher code.** The stream and string functions of the C++
  headers are generated in the launcher with the same flags and register
  conventions of their own; 12 of them are identical so far
  (`config/zz/mhf/symbols.txt` gives their addresses, found from the calls of
  identical instructions).
- **WinMain** (`src/mhf/unit_00402534.cpp`): identical.
  What was searched for a long time as a source form (`mov eax, 1; test eax, eax;
  je`, reproduced with inline assembly, which then changed the frame order) is a
  patch of the dump: the source calls 0x405E60 there (`notes/PE.md`). Lesson: an
  instruction pattern no compiler emits, next to a function without caller, is a
  patch until proven otherwise.
- **Global pointer or local copy decides the registers** (WinMain): reading the
  launcher through the global at every use (`D_00449190->x`), with a local pointer
  only for the three first statements, gives the target's registers (0x400 in
  `edi`, the command line spilled to the stack); a local copy reloaded once and used
  everywhere gives another allocation.
- **`str()` conventions, solved: some library members keep the standard
  convention.** In the original, `basic_string::assign` (three overloads, 0x404511,
  0x404524, 0x405136), `_Grow`, `_Inside`, `erase`, `_Copy` and `_Allocate<char>`
  take `this` in `ecx` and their arguments on the stack (`ret n`), although every
  caller left in the image is whole-program code; so the constructor
  `string(const char *, size_t)` (0x4044ED) is not inlined in `stringbuf::str`, and
  the conventions of `stringbuf::str` and `ostringstream::str` follow from that.
  Hypothesis for the cause: native objects of the C++ library pulled into the link
  referred to these members (their own copies lost the COMDAT selection), which
  forbids a custom convention, and those callers were then removed as unreferenced.
  `symbols.txt` marks them `pinned`: `tools/link_compare.py` always gives them a
  native caller. With it WinMain, 0x402242 and both `str()` are identical.
  Conversely, functions that code outside the sources seems to call (catch and
  unwind funclets are not attributed to their function) but that have a custom
  convention in the original are marked `free`.
  Checked on a small program linked against the real static libraries
  (2026-12-06, same flags): there `assign` keeps the standard convention and
  `_Allocate<char>` and the `basic_streambuf` destructor come out as in the
  original, so the cause is the link context, not the sources. In the comparison
  link, which replaces the libraries by stubs, two helpers the original inlines
  everywhere (`bad_alloc(const char *)`, the scalar deleting destructor of
  `locale`) stay out of line unless a native object refers to them: they are
  pinned by name (`- function <name> pinned`, no address). A native copy defined
  in an object linked first does not replace the copy of the sources (tried: the
  whole-program copy wins the selection). Linking the comparison against the real
  libraries was tried too: it changes the stack alignment and the import slots of
  the launcher's own functions (102 identical instead of 121), so the stubs stay.
  Reading rule: `push ebp; mov ebp, esp` + stack arguments + `ret n` in a function
  only called by whole-program code means `pinned`; a register argument other than
  `this` in `ecx` means `free`.

## Probes

`tools/probes/mhf_leaf.cpp`: four small functions of `mhf.exe` (0x401894, 0x4018BF,
0x401D40, 0x401E0A), written as C++ with C linkage. Relocated words and direct call
operands are not compared.

Without link-time code generation (`tools/msvc_probe.py`, object compared):

| Flags | Identical |
|---|---|
| `/O1 /Oy-` | 3/4 |
| `/O1 /Oy- /GS-` | 3/4 |
| `/O1` | 0/4 |
| `/O2`, `/O2 /Oy-`, `/Ox`, `/Od` | 0/4 |

With it (`tools/probes/ltcg_probe.py`: `/GL`, linked into a DLL with `link /LTCG`):

| Flags | Identical |
|---|---|
| `/GL /O1 /Oy-` | 4/4 |
| `/GL /O1 /Oy- /GS-`, `/GL /O1 /Oy- /Ob2` | 4/4 (these flags change nothing here) |
| `/GL /O1` | 1/4 |
| `/GL /O2 /Oy-`, `/GL /Ox /Oy-` | 0/4 |

What the probes show:

- **Optimisation for size with frame pointers** (`/O1 /Oy-`): `xor eax, eax; inc eax`
  for `return 1`, `and dword ptr [mem], 0` for a store of zero, `push ebp; mov ebp,
  esp` kept, functions not aligned (each starts where the previous one ends).
- **What link-time code generation changes** (0x401E0A, the one function the plain
  object misses): the function stores through a pointer read from a global, then
  reads the global again. Compiled alone, the compiler reloads the global after the
  store (the store could change it); in the whole program it knows the global's
  address is never taken, keeps the pointer in a register and picks other registers.
  A file-local (`static`) global written by another function of the file gives the
  same code without `/GL` (4/4): useful to try a function quickly, not for the
  build, where the symbol must be the real one.
- So: a function's code can depend on the rest of the program. Comparing an object
  compiled alone is a fast first check that is right for most small functions; the
  reference is a link with `/LTCG`.

### Partial programs

`tools/probes/partial_ltcg.py`: the probe file, always `/GL /O1 /Oy-` and linked
with `/LTCG`, beside different companions. Only 0x401E0A is sensitive (the other
three are identical in every variant).

| Variant | Global `D_00449190` defined in | Other users of the global | 0x401E0A |
|---|---|---|---|
| A | a `/GL` object | a `/GL` function writes it | identical |
| G | a `/GL` object | none | identical |
| B | a native object (no `/GL`) | a native function writes it | identical |
| H | a native object | none | identical |
| C | a `/GL` object | a native function writes it | differs (reloads the global) |
| D | a `/GL` object | a native function reads it | differs |
| F | a `/GL` object | a `/GL` function writes it in inline assembly | differs |

Reading, on this one function: the whole-program knowledge holds when the global is
defined in native code (B, H), or defined in `/GL` code with only `/GL` C/C++ users
(A, G). It is lost when the global is defined in `/GL` code and native code or
inline assembly refers to it (C, D, F).

Consequence for a build that mixes source and original code: keep **every global
defined in the native part** (data taken from the original image) while any of its
users is still original code; functions written in C++ are `/GL` objects that refer
to those globals. A global moves to the source only when all its users are source.
Original code must not be written as inline assembly inside `/GL` files.

### What the callers change

Seen on the first units of `src/mhf` (`tools/link_compare.py`, 2026-12-06):

- **`/GS` is on** (the default): functions with a local buffer load the cookie at
  0x44145C and end with a call to 0x407541 (0x401DA7, 0x402003, 0x402091).
- **Arguments in registers.** A function whose callers are all in the program can
  get its own convention: 0x402091 takes its argument in `edi`, 0x402003 in `esi`
  and `ebx`, 0x401A51 in `eax` plus one on the stack. The source declares plain
  parameters; the linker chooses. It needs every caller to be in the link: with a
  caller missing, the function keeps the standard convention.
- **The reverse.** A function linked with only one of its callers is specialised
  for it (0x401D69 lost its parameter when its only caller in the link passed a
  constant). `link_compare.py` therefore adds a native object that calls every
  source function the original also calls from code the sources lack.
- **Stack alignment is set once, at the top of the call tree.** `WIN32_FIND_DATAA`
  is placed 8-aligned (a `char[0x140]` in its place removes the effect). A function
  holding one (0x402003, 0x402091) does not realign the stack in the original: its
  callers keep the stack 8-aligned with padding (4 unused bytes in the frame of
  0x40247B, a `push ecx` in 0x4021EE), up to 0x402534, which starts with
  `and esp, -8` and returns with `ret 0x10` (four stack arguments, standard call:
  the program's entry function as the runtime calls it; name not proven).
  Checked with a stand-in for 0x402534 kept out of the repository: when the top
  function has no 8-aligned local, its callees realign themselves (0x402100,
  0x402190 differ); when it has one, it realigns once and 0x402100, 0x402190 and
  0x40247B come out identical. 0x402003 and 0x4021EE still differ: their chain
  goes through 0x402242, not written.
- So five functions wait for 0x402534 and 0x402242 (`config/zz/mhf/unfinished.txt`).
  Both use `std::ostringstream` (constructor 0x4032D8, `<<` 0x4056E4 and 0x40586C,
  `str()` 0x40336A, destructor 0x402461: template code of the launcher, to
  identify). 0x402242 has an exception frame (prologue helper 0x409A93); 0x402534
  has none.
- **Runtime and C++ library code** (`tools/pe/libmatch.py`, 2026-12-06): 1430 code
  sections of `libcmt.lib` and `libcpmt.lib` are found in `mhf.exe`, relocations
  left out (176526 bytes, 1229 names in `config/zz/mhf/runtime_symbols.txt`). It
  proves 0x402534 is `_WinMain@16` (called by the start-up code of `wincrt0.obj`),
  0x407B7B `sprintf_s`, 0x412DD0 `memset`, 0x4084F6 `_splitpath_s`, 0x407832
  `_mbsicmp`, 0x409A93 `__EH_prolog3_GS`. Some names lie in the launcher's own
  area (0x4012C6 `std::locale::facet::_Incref`...): template and inline code of
  the C++ headers, the same bytes in the library and in the launcher. 1145
  sections are found at several places and stay unnamed.
- **WinMain written, not identical** (`src/mhf/unit_00402534.cpp`). With it in the
  link 0x402100, 0x402190 and 0x40247B are identical: the alignment rule above is
  confirmed on real code. Left in WinMain: the original keeps a copy of `line` in
  a stack slot (ours keeps it in a register, which shifts every register after
  it), tests a constant 1 that is not folded after `GetKeyboardLayout`
  (`mov eax, 1; test eax, eax; je`: an inlined function returning 1 is the usual
  cause; one attempt was not inlined), and calls `str()` with the stream in `eax`.
- **Import names.** The import table has `lstrcat`, `lstrcpy`, `lstrcpyn`,
  `lstrlen`, `lstrcmp` without the `A` the SDK macros add (the import library
  exports both spellings): the sources called them under these names without the
  macros. `include/mhf/launcher.h` declares them so.

Not established: the linker's function order and inlining decisions over the whole
launcher; whether the rule above holds for inlining and calling conventions (a
`/GL` function called from native code must keep its standard convention: expected,
not tested).

## Checked with the tools

A portable toolchain built from the owner's media by `tools/msvc10_extract.py`
(Visual Studio 2010 + Service Pack 1) compiles, links and runs test programs.

Rich headers of test programs built with it (`/O2 /MT`, a C file or the same file
as C++), read with `tools/pe/pe_info.py`:

| Build | Entry that appears for the test file |
|---|---|
| C file | one more object under product 0xAA, build 40219 |
| C++ file | one more under 0xAB, build 40219 |
| C file, `/GL` and `link /LTCG` | one object under 0xAE, build 40219 |
| C++ file, `/GL` and `link /LTCG` | one object under 0xAF, build 40219 |

The other entries of those programs: 0x9D (the linker, 1), 0x9E build 40219 (14
assembler objects of the static runtime), 0x93 build 30729 (import library
members of the Windows SDK v7.0A), 0x01 (imports), and the static runtime's own
84 C and 23 C++ objects. So, in the game's Rich headers:

- 0xAA / 0xAB / 0x9E / 0x9D with build 40219 are objects and tools of exactly this
  tool build;
- 0xAE and 0xAF are C and C++ objects compiled with `/GL`: the ~2200 objects of each
  game DLL are **C** compiled for link-time code generation, the two of `mhf.exe`
  are C++.

Static runtime: of the 1726 48-byte chunks of a test program's `.text` (static
`libcmt.lib` of SP1, chunks that are mostly zero or padding left out), 343 are found
byte for byte in `mhf.exe` (0x407DD0-0x4211CF), 356 in `mhl.dll`
(0x1003AEB0-0x1005188F) and 338 in `mhfo-hd.dll` (0x115ADB70-0x115CB1DF). Chunks
holding an address differ by layout, so this is a lower bound. The game links the
static C runtime of this tool generation; whether the service pack level is the
same was not tested against the runtime without the service pack. In `mhf.exe` the
code before 0x407DD0 (about 0x6DD0 bytes from 0x401000) is the candidate for the
launcher's own code (hypothesis: bounds not established).

## Evidence in the files

| Evidence | Where | Reading |
|---|---|---|
| Linker version field 10.0 | optional header, four files | a linker of the Visual Studio 2010 generation wrote the image |
| Rich header entries with build 40219 | four files (table below) | tools of Visual Studio 2010 SP1 (its build number) |
| PDB path `C:\mhf-jpn\trunk\develop\<name>.pdb` | debug directory of `mhf.exe`, `mhfo-hd.dll`, `mhfo.dll` | linked with debug information; the PDB files are not available |
| `.?AVerror_category@std@@` | `mhf.exe`, unnamed section at 0x441000 | C++ code using the standard library |
| Entry point `call` + `jmp` | `mhf.exe` 0x408B8C | shape of the Visual C++ runtime start-up (hypothesis until a library signature confirms it) |

## Rich headers

Printed by `tools/pe/pe_info.py`. The Rich header counts the objects the linker
read, by tool (product identifier) and tool build. The meaning of a product
identifier is **not** in the file: the readings of 0xAA, 0xAB, 0xAE, 0xAF, 0x9E,
0x9D, 0x93 and 0x01 are checked above; the others come from the public identifier
lists used by Rich-header tools (`notes/REFERENCES.md`) and are hypotheses.

| Product | Build | `mhf.exe` | `mhl.dll` | `mhfo-hd.dll` | `mhfo.dll` | Reading (hypothesis) |
|---|---|---|---|---|---|---|
| 0xAA | 40219 | 131 | 152 | 186 | 184 | VS2010 SP1 C compiler objects |
| 0xAB | 40219 | 60 | 108 | 79 | 81 | VS2010 SP1 C++ compiler objects |
| 0xAB | 30319 | | | 1 | | VS2010 (no service pack) C++ object |
| 0x9E | 40219 | 26 | 27 | 44 | 49 | VS2010 SP1 assembler objects |
| 0xAE | 40219 | | | 2201 | 2170 | VS2010 SP1 objects compiled for link-time code generation (C) |
| 0xAF | 40219 | 2 | | | | same, C++ |
| 0x9A, 0x9B, 0x9D | 40219 | 1 each | 1 each | 1 each | 1 each | resource converter, export file, linker |
| 0x93 | 30729 | 15 | 29 | 31 | 27 | import libraries built with VS2008 SP1 tools |
| 0x83, 0x84 | 30729 | | 5 | 3 + 1 | 1 + 1 | VS2008 SP1 compiler objects (a library) |
| 0x7B | 50727 | | | 6 | 4 | VS2005 objects (a library) |
| 0x9C | 21202 | | | 2 | | import library, another tool build |
| 0x98 | 20115 | 1 | | | | not read yet |
| 0x0B | 9782 | 9 | | | | objects of an older tool generation (a library) |
| 0x19, 0x5D, 0x5F, 0x60 | 9210, 4035 | | 2, 2, 1 | | 2, 4, 3, 1 | older tool generations (libraries) |
| 0x1C, 0x1D, 0x12, 0x00 | 9178, 8444, 0 | | | | 1, 76, 1, 8 | older tool generations (libraries; `mhfo.dll` only) |
| 0x01 | 0 | 205 | 338 | 332 | 318 | imported functions (the count equals or exceeds the import table's) |

What this suggests for the work, all to be confirmed:

- The game code of `mhfo-hd.dll` and `mhfo.dll` would be the ~2200 objects compiled
  for link-time code generation: the code is then generated by the linker over the
  whole program, with inlining across files and calling conventions of its own
  choice. This is the main risk of the project (FUEL notes in
  `notes/REFERENCES.md`).
- `mhf.exe` would hold 2 such objects (the launcher's own code) beside 191 ordinary
  C / C++ objects and 26 assembler objects, a count that fits a statically linked
  C runtime. `mhl.dll` has none.
- Several libraries built with older compilers are linked in; each will need its
  own compiler once identified.

## To prove (probes)

1. Done: the Visual Studio 2010 SP1 x86 compiler and linker run from
   `build/compilers/msvc10sp1/`.
2. Done for four functions of `mhf.exe` ("Probes" above). Left: functions with
   local buffers (`/GS`), exception handling (`/EHsc`), floating point (`/arch`,
   `/fp`), larger functions with inlining; the same for `mhl.dll` and the game DLLs
   (their functions are 16-aligned, which `/O1` does not give: another flag set,
   hypothesis).
3. Answered for these probes: without `/GL` most functions come out identical, but
   not all; the reference comparison needs a link with `/LTCG`.
4. Identify the statically linked runtime (version, static or DLL: the import
   tables show no `msvcr*.dll`, which points to a static runtime) so that its
   functions are told apart from game code.
