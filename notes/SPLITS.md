# Splits

Bounds of the pieces each image is cut into and what proves them. A split that
builds proves the bytes, not a translation unit.

## Current pieces (2026-12-06)

`tools/pe/split.py` derives the pieces from the PE headers: the headers, the raw
data of each section, any file range no section covers, and the overlay. There is
no hand-written split configuration yet.

`mhf.exe`:

| File offset | Size | Piece | Contents |
|---|---|---|---|
| 0x0 | 0x400 | `headers` | DOS header, Rich header, PE headers, section table |
| 0x400 | 0x39000 | `0_text` | `.text` (virtual address 0x401000) |
| 0x39400 | 0x6C00 | `1_data` | `.data` (0x43A000) |
| 0x40000 | 0x4400 | `2_sec2` | unnamed section (0x441000) |
| 0x44400 | 0x9FA00 | `3_rsrc` | `.rsrc` (0x44B000) |
| 0xE3E00 | 0x200 | `4_edata` | `.edata` (0x4EB000) |
| 0xE4000 | 0x1000 | `5_idata` | `.idata` (0x4EC000) |
| 0xE5000 | 0x19F0 | `overlay` | signature blob |

The other images: `build/zz/split/<module>/pieces.txt` after a build.

## Region map

None yet. To establish for `mhf.exe` first: the bounds of the C runtime and other
library code against the launcher's own code, with the evidence for each bound.
