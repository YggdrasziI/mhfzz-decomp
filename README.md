Monster Hunter Frontier ZZ (PC)
===============================

> [!IMPORTANT]
> AI Disclosure:
> AI was used for the following tasks:
> - Writing commentary (primarily translating into English and formatting).
> - Documenting and citing the various sources used in the project (see PROVENANCE.md, REFERENCE.md, and more generally the files contained within the "notes" directory).
> - Writing code (C, C++, Python, etc.—I used it as a tool) and reviewing my own work (yes, some code was written by AI, but it was verified by a human; I didn't simply type "Claude, decompile this for me").

A work-in-progress matching decompilation of the Windows client of Monster Hunter
Frontier Z Zenith (the final version of the game, binaries of 2019-09-02).

> [!NOTE]
> No port is planned for the time being, but should that change, the link will appear here

This repository does **not** contain any game file, asset or assembly whatsoever. An
existing copy of the game client is required.

The build rebuilds these four files (32-bit x86 PE images, unpacked: see
`notes/PE.md`):

File          | Role | SHA1
------------- | ---- | ----
`mhf.exe`     | launcher executable | `7afcd4eec23c4e5dc8e9e1ee2eedf2571c8810f2`
`mhl.dll`     | launcher library | `767a01be74fa9efd4b032b9056b96a6e0e080213`
`mhfo-hd.dll` | game, high-definition renderer (Direct3D 9) | `f67b924e052a6c3bc7d91a0f93d064595e6bca03`
`mhfo.dll`    | game, standard renderer (Direct3D 8) | `74a435452252b9133adabf19ecc1244d7b188305`

The work starts with `mhf.exe`, the smallest of the four.

Progress
========

No C unit yet: each image is rebuilt from the pieces of its split
(`notes/PROGRESS.md`).

Dependencies
============

- [Python](https://www.python.org/downloads/) 3.11+ in `%PATH%`, then
  `pip install -r tools/requirements.txt`.
- [ninja](https://github.com/ninja-build/ninja/releases) in `%PATH%`
  (`pip install ninja` works too).

The compiler is Visual C++ 2010 SP1 (`notes/COMPILER.md`); the build does not need
it for now, the probes do (`tools/msvc_probe.py`, `tools/probes/`). With the Visual Studio 2010 media and the
Service Pack 1 media (folders or mounted images) and [7-Zip](https://www.7-zip.org/),
on Windows:

```
python tools/msvc10_extract.py <VS2010 media> <SP1 media> build/compilers/msvc10sp1
```

Building
========

1. Copy `mhf.exe`, `mhl.dll`, `mhfo-hd.dll` and `mhfo.dll` to `orig/zz/`.
2. Run:

   ```
   git submodule update --init
   python tools/configure.py
   ninja
   ```

   A build ends with one `build/zz/<file>: OK` line per file.

`python tools/pe/pe_info.py orig/zz/<file>` prints the inventory of an image
(headers, sections, Rich header, imports, exports).

Documentation
=============

- `SPEC.md`: target files, toolchain, build pipeline, acceptance criteria, naming.
- `notes/`: PE layout and packer traces, compiler evidence, splits, matching
  techniques, references and provenance of reused code, progress log.
