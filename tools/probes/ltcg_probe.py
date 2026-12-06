"""Link-time code generation probe for tools/probes/mhf_leaf.cpp.

    python tools/probes/ltcg_probe.py [flags, default /O1 /Oy-]

Compiles the probe file with /GL, links it with a second file that defines its
globals into a DLL (link /LTCG), and compares each func_<address> with mhf.exe.
Relocated words (the DLL's base relocations) and the operands of direct calls are
left out. The last line is `<identical>/<functions> <flags>`.
"""
import os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools/pe"))
import pe
import functions

tc = ROOT / "build/compilers/msvc10sp1"
env = dict(os.environ)
env["PATH"] = f"{tc/'bin'};{env['PATH']}"
env["INCLUDE"] = f"{tc/'include'};{tc/'sdk'/'include'}"
env["LIB"] = f"{tc/'lib'};{tc/'sdk'/'lib'}"
work = Path(tempfile.mkdtemp())
flags = sys.argv[1:] or ["/O1", "/Oy-"]

(work / "globals.cpp").write_text(r'''
#include <windows.h>
extern "C" {
struct Launcher { HINSTANCE unk0; char pad4[0x1820]; HANDLE unk1824; HANDLE unk1828; };
Launcher *D_00449190;
char D_004491F0[0x400];
char D_00449710[0x104];
char D_00449818[0x400];
extern const char D_0043D7F0[] = "Monster Hunter Frontier Z";
extern const char D_0043D8A0[] = "%s %s";
int func_00407B7B(char *buffer, unsigned int size, const char *format, ...) { return wvsprintfA(buffer, format, (va_list)(&format + 1)) + size; }
void set_launcher(Launcher *p) { D_00449190 = p; }
}
''')
names = ["func_00401894", "func_004018BF", "func_00401D40", "func_00401E0A", "set_launcher"]
cl = [str(tc / "bin/cl.exe"), "/nologo", "/c", "/GL", *flags]
for src in (ROOT / "tools/probes/mhf_leaf.cpp", work / "globals.cpp"):
    r = subprocess.run(cl + [str(src)], env=env, cwd=work, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout + r.stderr)
r = subprocess.run([str(tc / "bin/link.exe"), "/nologo", "/DLL", "/LTCG", "/NOENTRY", "/MAP:t.map", "/OUT:t.dll",
                    "mhf_leaf.obj", "globals.obj", "user32.lib", "kernel32.lib"] + [f"/EXPORT:{n}" for n in names],
                   env=env, cwd=work, capture_output=True, text=True)
if r.returncode: sys.exit(r.stdout + r.stderr)

dll = pe.load(work / "t.dll")
game = pe.load(ROOT / "orig/zz/mhf.exe")
rel = {rva for rva, _ in dll.relocations()}
exports = {n: rva for _, rva, n in dll.exports()[1]}
code = functions.Code(dll)
good = 0
for n in names[:-1]:
    rva = exports[n]
    va = int(n[5:], 16)
    start = dll.image_base + rva
    size = code.follow(start)["end"] - start
    ours = dll.read_rva(rva, size)
    orig = game.read_rva(va - game.image_base, len(ours))
    mask = set()
    for i in range(len(ours)):
        if rva + i in rel: mask.update(range(i, i + 4))
        if ours[i] == 0xE8 and orig[i] == 0xE8: mask.update(range(i + 1, i + 5))
    diff = [i for i in range(len(ours)) if i not in mask and ours[i] != orig[i]]
    good += not diff
    print(n, "identical" if not diff else f"{len(diff)} differ of {len(ours)}", f"({len(ours):#x} bytes)")
    if diff: print("  ours", ours.hex(), "\n  orig", orig.hex())
print(f"{good}/{len(names)-1} /GL {' '.join(flags)} + link /LTCG")
