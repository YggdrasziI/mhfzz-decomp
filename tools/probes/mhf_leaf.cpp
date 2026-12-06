// Compiler probe: small functions of mhf.exe, to find the compiler flags
// (tools/msvc_probe.py). Names are addresses; nothing here is a proven name.

#include <windows.h>
#include <stdarg.h>

extern "C" {

struct Launcher {
    HINSTANCE unk0;
    char pad4[0x1820];
    HANDLE unk1824;
    HANDLE unk1828;
};

extern Launcher *D_00449190;
extern char D_004491F0[0x400];
extern char D_00449710[0x104];
extern char D_00449818[];
extern const char D_0043D7F0[];   // "Monster Hunter Frontier Z"
extern const char D_0043D8A0[];   // "%s %s"

int func_00407B7B(char *buffer, unsigned int size, const char *format, ...);

void func_00401894(UINT type, const char *format, ...) {
    va_list args;

    va_start(args, format);
    wvsprintfA(D_00449818, format, args);
    MessageBoxA(NULL, D_00449818, D_0043D7F0, type);
}

char *func_004018BF(UINT id) {
    D_004491F0[0] = 0;
    LoadStringA(D_00449190->unk0, id, D_004491F0, 0x400);
    return D_004491F0;
}

char *func_00401D40(const char *text) {
    func_00407B7B(D_00449710, 0x104, D_0043D8A0, D_0043D7F0, text);
    return D_00449710;
}

int func_00401E0A(void) {
    HANDLE handle;

    handle = D_00449190->unk1828;
    if (handle != NULL) {
        ReleaseMutex(handle);
        CloseHandle(D_00449190->unk1828);
        D_00449190->unk1828 = NULL;
    }
    handle = D_00449190->unk1824;
    if (handle != NULL) {
        ReleaseMutex(handle);
        CloseHandle(D_00449190->unk1824);
        D_00449190->unk1824 = NULL;
    }
    return 1;
}

}
