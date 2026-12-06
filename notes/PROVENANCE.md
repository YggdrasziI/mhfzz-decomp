# Provenance of reused code and data

Every file, function or data set taken from another project, with the project, its
commit, its license (or its absence and the owner's approval) and the changes made.

## Tools

- `tools/common`: [decomp-tools](https://github.com/YggdrasziI/decomp-tools), a git
  submodule of the owner, CC0-1.0, which records its own provenance (its
  `README.md`).
- `tools/msvc10_extract.py`: written for this project (CC0-1.0). It reads the
  user's own Visual Studio media; no Microsoft file is copied into the repository.
- `tools/pe/` and `tools/configure.py`: written for this project (CC0-1.0, as
  `LICENSE`). The PE and Rich header layouts come from the format's public
  documentation; no code was copied.
- `LICENSE` (CC0-1.0) is the same as the owner's other decompilation projects'.

## Names and knowledge from other projects

Nothing reused yet. Rules for what `notes/REFERENCES.md` lists:

- A name or a structure layout taken from another build of the game, from a server
  emulator or from a community naming project is a **hint**. It is logged here with
  its source and commit when it enters a file of this repository, and it becomes a
  fact only when the code of this client confirms it.
- A project without a license (for example a naming database published without
  one): nothing is copied from it without the owner's approval, logged here.
- [yamahuser/mhfz-decomp](https://github.com/yamahuser/mhfz-decomp) (no license):
  the owner approved on 2026-12-06 the use of its function names as hints. Nothing
  taken from it yet; each use is logged here with its commit.
- No code of a server emulator is copied; the protocol knowledge it documents can
  be cited with its file and commit.
