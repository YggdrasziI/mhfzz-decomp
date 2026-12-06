# Matching notes

Techniques that made a function match, with the function that proves each one.

## How a function is checked

`python tools/link_compare.py -v` (needs the compiler, `notes/COMPILER.md`):

1. every `src/mhf/**/*.cpp` is compiled with `/GL` and the flags of `decomp.toml`;
2. the objects are linked with `link /LTCG` into a throw-away DLL. What the
   sources do not define comes from the original: globals (`D_<address>`) and
   import slots as absolute symbols at their original address, functions
   (`func_<address>`) as one-byte stubs;
3. each `func_<address>` of the sources is compared with the original instruction
   by instruction. Address operands must be the original ones; a call must reach
   the function named after the original target.

A fourth object calls every source function that the original also reaches from
code the sources lack (a direct call from elsewhere, or its address stored): such a
function must keep its standard convention. The others are left to the linker,
which may pass their arguments in registers as the original does; `-v` lists them.
Names that are not address names are in `config/zz/mhf/runtime_symbols.txt`
(generated: `python tools/pe/libmatch.py orig/zz/mhf.exe <libcmt.lib> <libcpmt.lib>
-o config/zz/mhf/runtime_symbols.txt`) and `config/zz/mhf/symbols.txt` (by hand,
wins). The link uses no library: a runtime function is a stub at its original
address; a copy of library template code that the sources generate is not
compared. A symbol with no known address is linked as a stub and counted: what
refers to it differs.

A function that differs stays in the sources only when
`config/zz/mhf/unfinished.txt` lists it with what differs: removing it would change
its callees (they would lose a caller). `--check` fails when a function not listed
differs, and when a listed one is identical; `--report <file>` writes
`<address> <size> <identical>` lines. `tools/msvc_probe.py` (one file, no link) is
a faster first look that is wrong for functions the whole-program analysis changes.

Limits, known: the compared code is not yet put back into the rebuilt image (the
image still comes from the split alone), the stubs hide what inlining an original
callee would do, and the check does not run in CI (no compiler there).

A function called from original code is declared with a `func_` stub only when the
sources do not define it; calls to an absolute symbol would be turned into calls
through a pointer by the linker, hence the stubs.

## Techniques

- **Two error blocks, not one** (0x4021EE): `if (!a()) { report(X); return 2; }
  if (!b()) { report(Y); return 2; }` gives the original's merged tail
  (`push X` ... `push Y; jmp`); one shared block with a variable does not.
- **Order of the cases = order of the exception states** (0x402242): the block
  whose stream gets state 0 comes first in the source.
- **`switch` with a repeated body** (0x402242): `case 1: A; break; case 8: B; break;
  default: A;` gives `dec eax; je; sub eax, 7; jne`.
- **`if` instead of `?:`** (WinMain): `name = A; if (c) name = B;` gives
  `mov ecx, A; jne; mov ecx, B`.
- **Local pointer for a global structure** (WinMain): `p = &g; memset(p, 0, n);
  p->x = v; G = p;` keeps the pointer in a register until the last store.
- **Early `return 0` or one `return 0` at the end** (0x401912, 0x401A51): the original
  wraps the body in the positive test (`if (length > 0) { ... }  return 0;`); an
  early `if (length <= 0) return 0;` inverts the first jump.
- **Small array cleared with `memset`** (0x401AB5): `memset(a, 0, sizeof(a))` of 16
  bytes is four `stosd`; `= ""` and `= {0}` give a byte store and 15 bytes.
- **Statement order shows in which register holds zero** (0x401AB5): the original
  clears one array, stores the fields, clears the other array, then calls `memset`
  on the large buffers; found by trying the orders.
- **Shared tail in the later block** (0x401AB5): two cases ending with the same call
  merged by the compiler keep the call in the first block; the original has it in
  the second, which a `goto` from the first case to a label in the second gives.
- **Where the shared `return 0` sits** (0x402DA5): a `case` that ends with `return 0;`
  instead of `break;` keeps the `xor eax, eax` in its block; the other cases jump to it.
- **Cases that store their own constant** (0x405DD5): `mov ecx, 0x3F3; cmp edi, ecx; je`
  comes from one `case` per value, each storing its constant; a shared body storing
  the tested variable gives a range test.
- **Unsigned result** (0x405E60): `ja`/`je` pairs in a `switch` mean the value is unsigned.
- **A call per case** (0x405E60): `push id; jmp` to one call is `text = f(id); break;`
  in every case, not an `id` variable and one call after the `switch`.
- **A name the tool does not know**: `link_compare.py -v` lists the symbols that
  identical instructions reach, with the original address: add them to
  `config/zz/mhf/symbols.txt` (`free` when the original passes arguments in
  registers).

- **Early return for the failure value** (0x401DA7): `if (handle == NULL) return 0;
  CloseHandle(handle); return 1;` lets the compiler return the register that
  already holds zero; `if (handle != NULL) { ...; return 1; } return 0;` emits a
  separate `xor eax, eax`.
- **A function with register arguments needs its callers** (0x402091): written with
  an ordinary parameter, identical only once 0x402100, its only caller, is in the
  link.

- **Test a local, use the field again** (0x401E0A): `handle = p->x; if (handle !=
  NULL) { f(handle); g(p->x); p->x = NULL; }` gives the original's
  `mov ecx, [eax+x]; test ecx, ecx; push ecx` followed by a second read for `g`.
- **Globals not reloaded** (0x401E0A): identical only with `/GL` and `/LTCG`
  (`notes/COMPILER.md`, "Partial programs"). Nothing to change in the source.
- **Variadic wrapper** (0x401894): `va_start` then the `va_list` passed to
  `wvsprintfA` gives `lea eax, [ebp+0x10]; push eax`.
- **`return` in each case instead of `break`** (0x401E6F): with `break` and one
  `return 1;` after the `switch`, every instruction was the original''s except the
  register of the shared constant 1 (`ebx` for `edi`); with `return 1;` at the end
  of each case the function is identical. When only a callee-saved register differs,
  try where the returns are written before anything else: local variables, their
  order and the callees had no effect here.
- **Library template code that differs is first a question of calling convention**
  (`notes/COMPILER.md`, "`str()` conventions"): check `pinned` and `free` of the
  function and of its callees in `symbols.txt` before touching the sources.
