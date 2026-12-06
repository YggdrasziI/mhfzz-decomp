# Progress log

| Date | Commit | Matched code | Matched functions | Units (matching / total) | Milestone |
|---|---|---|---|---|---|
| 2026-12-06 | | 591 bytes of `mhf.exe` | 8 | 3 / 4 | Eight functions identical, four unfinished (stack alignment set by callers not written yet, `config/zz/mhf/unfinished.txt`); `/GS` confirmed; first function with register arguments (0x402091) |
| 2026-12-06 | | 228 bytes of `mhf.exe` | 4 | 3 / 3 | First source units (`src/mhf/`), identical after a link with `/LTCG` (`tools/link_compare.py`); unit bounds are a guess, the code is not yet put back into the image |
| 2026-12-06 | | 0 bytes | 0 | 0 / 0 | Compiler found for `mhf.exe`: Visual C++ 2010 SP1, `/GL /O1 /Oy-` + `link /LTCG`, four probe functions identical (not linked into the image) |
| 2026-12-06 | | 0 bytes | 0 | 0 / 0 | The four images are rebuilt from the pieces of their split (`build/zz/mhf.exe: OK`, `mhl.dll`, `mhfo-hd.dll`, `mhfo.dll`) |
