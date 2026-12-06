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

`--check` fails when a function differs; `--report <file>` writes
`<address> <size> <identical>` lines. `tools/msvc_probe.py` (one file, no link) is
a faster first look that is wrong for functions the whole-program analysis changes.

Limits, known: the compared code is not yet put back into the rebuilt image (the
image still comes from the split alone), the stubs hide what inlining an original
callee would do, and the check does not run in CI (no compiler there).

A function called from original code is declared with a `func_` stub only when the
sources do not define it; calls to an absolute symbol would be turned into calls
through a pointer by the linker, hence the stubs.

## Techniques

- **Test a local, use the field again** (0x401E0A): `handle = p->x; if (handle !=
  NULL) { f(handle); g(p->x); p->x = NULL; }` gives the original's
  `mov ecx, [eax+x]; test ecx, ecx; push ecx` followed by a second read for `g`.
- **Globals not reloaded** (0x401E0A): identical only with `/GL` and `/LTCG`
  (`notes/COMPILER.md`, "Partial programs"). Nothing to change in the source.
- **Variadic wrapper** (0x401894): `va_start` then the `va_list` passed to
  `wvsprintfA` gives `lea eax, [ebp+0x10]; push eax`.
