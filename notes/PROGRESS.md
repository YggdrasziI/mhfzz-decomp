# Progress log

| Date | Commit | Matched code | Matched functions | Units (matching / total) | Milestone |
|---|---|---|---|---|---|
| 2026-12-06 | | 11413 bytes of `mhf.exe` | 121 | 0 / 121 | Every function written so far is identical: the launcher's own code 0x401868-0x402E81 and 0x405D89-0x40609C and the template code it generates |
| 2026-12-06 | | 10350 bytes of `mhf.exe` | 111 | 8 / 119 | Library members with the standard convention pinned: WinMain, 0x402242 and `str()` identical; 8 functions left (7 of library template code, 0x401E6F) |
| 2026-12-06 | | 4685 bytes of `mhf.exe` | 57 | 9 / 11 | Two patches of the dump found and undone for the comparison; 0x405E60 identical, WinMain one instruction off |
| 2026-12-06 | | 4223 bytes of `mhf.exe` | 55 | 9 / 11 | Unit 0x405D89 (wrapper of the library at 0x4215A0, callback, 0x406016 to 0x40609C): 16 functions identical, 0x405E60 one byte off (suspected patch of the dump) |
| 2026-12-06 | | 3913 bytes of `mhf.exe` | 40 | 9 / 11 | Callbacks, the dialog 0x66 (0x402A20 to 0x402DA5) and 0x406016 identical; the launcher's own code from 0x401868 to 0x402E81 is all written |
| 2026-12-06 | | 2675 bytes of `mhf.exe` | 27 | 6 / 8 | Command line: 0x401912, 0x401A51, 0x401AB5 identical; 0x401E6F written, one register differs |
| 2026-12-06 | | 1605 bytes of `mhf.exe` | 24 | 5 / 7 | Flags completed (`/Oi`, `/EHsc`, C++ linkage); 0x402003 and 0x4021EE identical; 12 template functions of the C++ library identical; 26 functions unfinished, WinMain and 0x402242 among them |
| 2026-12-06 | | 923 bytes of `mhf.exe` | 11 | 4 / 6 | Runtime code named from the libraries (1229 names, `WinMain` proven at 0x402534); `WinMain` written, not identical; 0x402100, 0x402190, 0x40247B identical with it |
| 2026-12-06 | | 591 bytes of `mhf.exe` | 8 | 3 / 4 | Eight functions identical, four unfinished (stack alignment set by callers not written yet, `config/zz/mhf/unfinished.txt`); `/GS` confirmed; first function with register arguments (0x402091) |
| 2026-12-06 | | 228 bytes of `mhf.exe` | 4 | 3 / 3 | First source units (`src/mhf/`), identical after a link with `/LTCG` (`tools/link_compare.py`); unit bounds are a guess, the code is not yet put back into the image |
| 2026-12-06 | | 0 bytes | 0 | 0 / 0 | Compiler found for `mhf.exe`: Visual C++ 2010 SP1, `/GL /O1 /Oy-` + `link /LTCG`, four probe functions identical (not linked into the image) |
| 2026-12-06 | | 0 bytes | 0 | 0 / 0 | The four images are rebuilt from the pieces of their split (`build/zz/mhf.exe: OK`, `mhl.dll`, `mhfo-hd.dll`, `mhfo.dll`) |
