"""List the functions of a PE image's code section by disassembly (x86, capstone).

    python tools/pe/functions.py orig/zz/mhf.exe [--start 0x401000 --end 0x407DD0]
                                 [--dump 0x401000]

A function start is: the entry point, an export, the target of a direct `call`, or
an address stored in a relocated word (DLLs). Each function is followed from its
start through its branches; its end is the highest instruction reached. This finds
no function that is only called through a pointer in an image without relocations.

Output: `<start> <end> <size> <calls made> <notes>` per function, where notes list
`indirect` (indirect jump: possible jump table), `xref=<n>` (direct callers).
`--dump` prints the disassembly of one function.
"""

import argparse
import struct
import sys
from pathlib import Path

import capstone
from capstone import x86_const as x86

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pe  # noqa: E402


class Code:
    def __init__(self, img: pe.Image):
        self.img = img
        self.sec = img.sections[0]
        self.base = img.image_base + self.sec.rva
        size = min(self.sec.raw_size, self.sec.vsize)
        self.data = img.data[self.sec.raw_offset:self.sec.raw_offset + size]
        self.end = self.base + len(self.data)
        self.md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        self.md.detail = True

    def has(self, va: int) -> bool:
        return self.base <= va < self.end

    def insn(self, va: int):
        off = va - self.base
        return next(self.md.disasm(self.data[off:off + 16], va, 1), None)

    def follow(self, start: int) -> dict:
        """Walk one function from `start`: {end, calls, indirect, insns}."""
        seen, todo = {}, [start]
        calls, indirect = [], False
        while todo:
            va = todo.pop()
            while self.has(va) and va not in seen:
                ins = self.insn(va)
                if ins is None:
                    break
                seen[va] = ins
                nxt = va + ins.size
                if ins.id == x86.X86_INS_CALL:
                    op = ins.operands[0]
                    if op.type == x86.X86_OP_IMM:
                        calls.append(op.imm & 0xFFFFFFFF)
                elif ins.id == x86.X86_INS_JMP:
                    op = ins.operands[0]
                    if op.type == x86.X86_OP_IMM:
                        target = op.imm & 0xFFFFFFFF
                        # a jump far backwards or far away is a tail call
                        if self.has(target) and start <= target < start + 0x4000:
                            todo.append(target)
                        else:
                            calls.append(target)
                    else:
                        indirect = True
                    break
                elif ins.id in (x86.X86_INS_RET, x86.X86_INS_RETF, x86.X86_INS_INT3):
                    break
                elif x86.X86_GRP_JUMP in ins.groups:
                    op = ins.operands[0]
                    if op.type == x86.X86_OP_IMM:
                        target = op.imm & 0xFFFFFFFF
                        if self.has(target) and start <= target < start + 0x4000:
                            todo.append(target)
                va = nxt
        end = max((va + i.size for va, i in seen.items()), default=start)
        return {"end": end, "calls": calls, "indirect": indirect, "insns": seen}


def find(code: Code) -> dict:
    img = code.img
    starts = set()
    entry = img.image_base + img.entry_rva
    if code.has(entry):
        starts.add(entry)
    for _, rva, _ in img.exports()[1]:
        if code.has(img.image_base + rva):
            starts.add(img.image_base + rva)
    for rva, kind in img.relocations():
        if kind == 3:
            raw = img.read_rva(rva, 4)
            if len(raw) == 4 and code.has(struct.unpack("<I", raw)[0]):
                starts.add(struct.unpack("<I", raw)[0])
    funcs, callers, todo = {}, {}, list(starts)
    while todo:
        va = todo.pop()
        if va in funcs:
            continue
        funcs[va] = code.follow(va)
        for target in funcs[va]["calls"]:
            callers[target] = callers.get(target, 0) + 1
            if code.has(target) and target not in funcs:
                todo.append(target)
    for va, f in funcs.items():
        f["xref"] = callers.get(va, 0)
    return funcs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image")
    ap.add_argument("--start", type=lambda s: int(s, 0))
    ap.add_argument("--end", type=lambda s: int(s, 0))
    ap.add_argument("--dump", type=lambda s: int(s, 0), help="disassemble one function")
    args = ap.parse_args()

    code = Code(pe.load(args.image))
    if args.dump is not None:
        f = code.follow(args.dump)
        for va in sorted(f["insns"]):
            ins = f["insns"][va]
            print(f"{va:08x}  {ins.bytes.hex():<24} {ins.mnemonic} {ins.op_str}")
        return
    funcs = find(code)
    lo = args.start if args.start is not None else code.base
    hi = args.end if args.end is not None else code.end
    for va in sorted(funcs):
        if lo <= va < hi:
            f = funcs[va]
            notes = [f"xref={f['xref']}"] + (["indirect"] if f["indirect"] else [])
            print(f"{va:08x} {f['end']:08x} {f['end'] - va:#7x} {len(f['calls']):3} {' '.join(notes)}")


if __name__ == "__main__":
    main()
