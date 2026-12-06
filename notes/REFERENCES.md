# References

Checked on 2026-12-06 unless a line says otherwise. A project listed here is a
source of hints or a tool, not of facts about this client (`notes/PROVENANCE.md`).

## Tools

- [encounter/objdiff](https://github.com/encounter/objdiff): object diff and
  report; lists x86 COFF objects as supported. Not set up here yet.
- [isledecomp/reccmp](https://github.com/isledecomp/reccmp): compares an original
  PE with a rebuilt one through the rebuilt image's PDB and address comments in the
  sources; per-function scores, export check. Needs a full link. Its documentation
  targets old Visual C++ versions; newer ones are described as in progress.
- [boricj/ghidra-delinker-extension](https://github.com/boricj/ghidra-delinker-extension)
  (Apache-2.0): exports relocatable COFF objects from a Ghidra program.
- [decompals/wibo](https://github.com/decompals/wibo): runs 32-bit Windows
  command-line programs on Linux (a candidate to run the compiler in CI).
- [dishather/richprint](https://github.com/dishather/richprint): prints Rich
  headers, with a list of product identifiers (the source of the readings in
  `notes/COMPILER.md`, to cross-check).
- [maci0/rebrew](https://github.com/maci0/rebrew) (MIT): compiler-in-the-loop
  workbench for x86 PE matching; young, no finished project found using it.
- Not usable for x86: [m2c](https://github.com/matt-kempster/m2c) (no x86 back
  end), [decomp-permuter](https://github.com/simonlindholm/decomp-permuter) (lists
  MIPS, PowerPC and ARM32). [decomp.me](https://decomp.me) has Visual C++ presets up
  to 8.0 (VS2005), none for VS2010.

## Matching projects on Windows x86 (method references)

- [isledecomp/isle](https://github.com/isledecomp/isle): LEGO Island, Visual C++
  4.2; an executable and a DLL rebuilt byte for byte, scored with reccmp.
- [happyhavoc/th06](https://github.com/happyhavoc/th06): Touhou 6, Visual Studio
  .NET 2002; reccmp, objdiff, ninja.
- [widberg/fmtk wiki, Decompilation](https://github.com/widberg/fmtk/wiki/Decompilation):
  FUEL, Visual Studio 2005 with `/GL` and `/LTCG`: delinking with Ghidra, relinking,
  import libraries from `.def` files, runtime initialisers, custom calling
  conventions produced by link-time code generation. The closest known case to this
  project's main risk.

## Monster Hunter Frontier: client

- [yamahuser/mhfz-decomp](https://github.com/yamahuser/mhfz-decomp) (no license):
  a naming and specification project for `mhfo-hd.dll`, not a matching one: a list
  of about 47000 functions with a name, a confidence and a subsystem, Ghidra
  scripts, format tools. Its notes say names came from an unstripped Wii U build of
  the game (about 102000 function symbols; the symbols themselves are not
  published) and from the Monster Hunter 2 decompilation below.
- [rockisch/mhf-iel](https://github.com/rockisch/mhf-iel): a launcher replacement
  that loads the game DLL itself. Its sources describe the data block `mhf.exe`
  builds and passes to `mhDLL_Main`, with addresses in `mhf.exe`.
- [Andoryuuta's GameGuard gist](https://gist.github.com/Andoryuuta/a51d9f79114d64946b9e0656cdc0a72e):
  names ASProtect as the protector and gives a way to tell when the DLL is unpacked
  in memory.
- [sebastian-heinz/mhf-server](https://github.com/sebastian-heinz/mhf-server): its
  README says the four binaries are packed with ASProtect and names an unpacking
  tool.

## Monster Hunter Frontier: server emulators and protocol

No official server binary is known to be public; these are reimplementations, used
here as protocol documentation only.

- [Mezeporta/Erupe](https://github.com/Mezeporta/Erupe) (Go; archived, read-only):
  packet identifiers, one structure per packet, the packet cipher, ECD and JPK file
  codecs; some comments give addresses of handlers in `mhfo-hd.dll`.
  [Houmgaor/Erupe](https://github.com/Houmgaor/Erupe) is an active fork.
- [Mezeporta/010Templates](https://github.com/Mezeporta/010Templates): 010 Editor
  templates for packets and data files.

## Monster Hunter Frontier: data formats

- [Houmgaor/ReFrontier](https://github.com/Houmgaor/ReFrontier): ECD / EXF
  encryption, JPK compression, archives, text and data tools.
- [var-username/Monster-Hunter-Frontier-Patterns](https://github.com/var-username/Monster-Hunter-Frontier-Patterns):
  ImHex patterns for `mhfdat.bin` and save data.
- [forward-fivers wiki](https://nilsimda.github.io/forward-fivers-wiki/docs):
  `mhfdat.bin`, `mhfinf.bin`, quest files.

## Related builds and games

- [Batenkaitos-dev/mh2-decomp](https://github.com/Batenkaitos-dev/mh2-decomp): a
  matching decompilation of Monster Hunter 2 (PlayStation 2), the game Frontier
  derives from; another compiler and CPU, so a source of names and structure, not
  of code generation.
- Wii U build of the game: reported unstripped by yamahuser/mhfz-decomp (above);
  not checked by this project.
