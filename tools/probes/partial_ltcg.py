"""Does a /GL function keep its code when the rest of the program is not /GL?

    python tools/probes/partial_ltcg.py

Each variant links the probe file into a DLL with link /LTCG and compares the four
probe functions with mhf.exe (`ok`, or differing bytes / size).

Variants of what surrounds tools/probes/mhf_leaf.cpp (always /GL /O1 /Oy-):
  A  globals + setter in a /GL object                      (baseline)
  B  globals + setter in a native (non-/GL) object
  C  globals in a /GL object, setter in a native object
  D  globals in a /GL object, native object only READS the global
  F  globals in a /GL object, setter written with inline assembly (/GL)
  G  globals in a /GL object, no setter at all
  H  globals in a native object, nothing else references them
"""
import os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools/pe"))
import pe, functions

tc = ROOT / "build/compilers/msvc10sp1"
env = dict(os.environ)
env["PATH"] = f"{tc/'bin'};{env['PATH']}"
env["INCLUDE"] = f"{tc/'include'};{tc/'sdk'/'include'}"
env["LIB"] = f"{tc/'lib'};{tc/'sdk'/'lib'}"
FLAGS = ["/O1", "/Oy-"]
HEAD = r'''
#include <windows.h>
extern "C" {
struct Launcher { HINSTANCE unk0; char pad4[0x1820]; HANDLE unk1824; HANDLE unk1828; };
'''
DATA = r'''
Launcher *D_00449190;
char D_004491F0[0x400];
char D_00449710[0x104];
char D_00449818[0x400];
extern const char D_0043D7F0[] = "Monster Hunter Frontier Z";
extern const char D_0043D8A0[] = "%s %s";
int func_00407B7B(char *buffer, unsigned int size, const char *format, ...) { return wvsprintfA(buffer, format, (va_list)(&format + 1)) + size; }
'''
EXT = "extern Launcher *D_00449190;\n"
SETTER = "void other(Launcher *p) { D_00449190 = p; }\n"
READER = "void *other(Launcher *p) { return D_00449190 == p ? D_00449190->unk1824 : 0; }\n"
ASM_SETTER = "void other(Launcher *p) { __asm { mov eax, p } __asm { mov D_00449190, eax } }\n"
END = "}\n"

# variant: (text of the /GL companion or None, text of the native companion or None)
VARIANTS = {
    "A": (HEAD + DATA + SETTER + END, None),
    "B": (None, HEAD + DATA + SETTER + END),
    "C": (HEAD + DATA + END, HEAD + EXT + SETTER + END),
    "D": (HEAD + DATA + SETTER.replace("other", "setter") + END, HEAD + EXT + READER + END),
    "F": (HEAD + DATA + ASM_SETTER + END, None),
    "G": (HEAD + DATA + END, None),
    "H": (None, HEAD + DATA + END),
}
NAMES = ["func_00401894", "func_004018BF", "func_00401D40", "func_00401E0A"]
game = pe.load(ROOT / "orig/zz/mhf.exe")


def run(cmd, cwd):
    r = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(" ".join(map(str, cmd)) + "\n" + r.stdout + r.stderr)


for key, (gl, native) in VARIANTS.items():
    work = Path(tempfile.mkdtemp())
    cl = [str(tc / "bin/cl.exe"), "/nologo", "/c", *FLAGS]
    run(cl + ["/GL", str(ROOT / "tools/probes/mhf_leaf.cpp")], work)
    objs, exports = ["mhf_leaf.obj"], list(NAMES)
    if gl:
        (work / "gl.cpp").write_text(gl)
        run(cl + ["/GL", "gl.cpp"], work)
        objs.append("gl.obj")
    if native:
        (work / "native.cpp").write_text(native)
        run(cl + ["native.cpp"], work)
        objs.append("native.obj")
    text = (gl or "") + (native or "")
    for n in ("other", "setter"):
        if f" {n}(" in text or f"*{n}(" in text:
            exports.append(n)
    run([str(tc / "bin/link.exe"), "/nologo", "/DLL", "/LTCG", "/NOENTRY", "/OUT:t.dll", *objs,
         "user32.lib", "kernel32.lib"] + [f"/EXPORT:{n}" for n in exports], work)
    dll = pe.load(work / "t.dll")
    code = functions.Code(dll)
    rel = {rva for rva, _ in dll.relocations()}
    exp = {n: rva for _, rva, n in dll.exports()[1]}
    res = []
    for n in NAMES:
        rva = exp[n]
        start = dll.image_base + rva
        size = code.follow(start)["end"] - start
        ours = dll.read_rva(rva, size)
        orig = game.read_rva(int(n[5:], 16) - game.image_base, len(ours))
        mask = set()
        for i in range(len(ours)):
            if rva + i in rel:
                mask.update(range(i, i + 4))
            if ours[i] == 0xE8 and i < len(orig) and orig[i] == 0xE8:
                mask.update(range(i + 1, i + 5))
        diff = [i for i in range(len(ours)) if i not in mask and ours[i] != orig[i]]
        res.append("ok" if not diff else f"{len(diff)}/{len(ours)}")
    print(key, dict(zip([n[5:] for n in NAMES], res)))
