#include <mbstring.h>
#include <stdlib.h>
#include <string.h>

#include <sstream>

#include "mhf/launcher.h"

#pragma warning(disable : 4035)
// Inlined in WinMain at 0x40279F: returns 1 through inline assembly.
static int inline_0040279F(void) {
    __asm { mov eax, 1 }
}
#pragma warning(default : 4035)

int WINAPI WinMain(HINSTANCE instance, HINSTANCE previous, LPSTR line, int show) {
    char path[0x400];
    char dir[0x100];
    char buffer[0x400];
    char ext[0x100];
    char fname[0x100];
    char drive[4];  // 4 although 3 is passed: with 3 it lands below the copy of line
    Launcher *launcher;
    int result;
    const char *name;

    launcher = &D_00447178;
    memset(launcher, 0, sizeof(Launcher));
    launcher->unk0 = instance;
    D_00449190 = launcher;
    GetModuleFileNameA(GetModuleHandleA(NULL), path, 0x400);
    _splitpath_s(path, drive, 3, dir, 0x100, fname, 0x100, ext, 0x100);
    sprintf_s(D_00449190->unk14, 0x400, D_0043D988, drive, dir);
    SetCurrentDirectoryA(D_00449190->unk14);
    if (!func_00401E6F(line)) {
        return -1;
    }
    launcher = D_00449190;
    switch (launcher->unkC) {
    case 1:
        func_0040247B(D_0043D81C);
        break;
    case 2:
        memset(buffer, 0, 0x400);
        if (lstrlen(launcher->unk1014) >= 1) {
            sprintf_s(buffer, 0x400, D_0043D978, D_0043D824, D_00449190->unk814, D_00449190->unk1014,
                      D_00449190->unk1814);
        }
        if (!func_00402135(D_0043D924, buffer, 1)) {
            func_00401894(0x10, func_004018BF(0x3F4));
        }
        break;
    case 6:
        func_0040247B(D_0043D844);
        break;
    case 8: {
        std::ostringstream stream;

        stream << D_0043D990 << D_00449190->unk814 << D_0043D984 << D_00449190->unk1014 << D_0043D984
               << D_00449190->unk1814;
        if (!func_00402135(D_0043D924, stream.str().c_str(), 1)) {
            func_00401894(0x10, func_004018BF(0x3F4));
        }
        break;
    }
    case 4:
        launcher->unk10 = 0;
        launcher->unk181C = 1;
        goto launch;
    case 3:
    case 7:
        launcher->unk10 = 1;
    default:
    launch:
        func_00402100();
        lstrcat(fname, ext);
        if (_mbsicmp((const unsigned char *)fname, (const unsigned char *)D_0043D924) != 0) {
            func_00401894(0x10, func_004018BF(0x3F7));
            return -1;
        }
        D_00449194 = GetKeyboardLayout(0);
        if (!inline_0040279F()) {
            return -1;
        }
        launcher = D_00449190;
        launcher->unk18B0 = func_00401868;
        launcher->unk18AC = func_0040187A;
        launcher->unk18B4 = func_0040188B;
        launcher->unk1E80 = func_00406016();
        sprintf_s(buffer, 0x400, D_0043D988, launcher->unk14, D_0043D92C);
        D_004491E8 = LoadLibraryA(buffer);
        if (D_004491E8 == NULL) {
            func_00401894(0x10, func_004018BF(0x3F8), buffer);
            return -1;
        }
        D_00449C28 = (int (*)(Launcher *))GetProcAddress(D_004491E8, D_0043D99C);
        if (D_00449C28 == NULL) {
            FreeLibrary(D_004491E8);
            func_00401894(0x10, func_004018BF(0x3F9));
            return -1;
        }
        result = D_00449C28(D_00449190);
        while (FreeLibrary(D_004491E8)) {
        }
        if (func_00402242(result) == 0) {
            if (D_00449194 != NULL) {
                ActivateKeyboardLayout(D_00449194, 0x10B);
            }
            name = D_0043D9B0;
            if (D_00449190->unk1D94 == 1) {
                name = D_0043D9BC;
            }
            sprintf_s(buffer, 0x400, D_0043D988, D_00449190->unk14, name);
            D_004491EC = LoadLibraryA(buffer);
            if (D_004491EC == NULL) {
                func_00401894(0x10, func_004018BF(0x3FA), D_0043D9C8);
                return -1;
            }
            D_00449C24 = (int (*)(Launcher *))GetProcAddress(D_004491EC, D_0043D9EC);
            if (D_00449C24 == NULL) {
                FreeLibrary(D_004491EC);
                func_00401894(0x10, func_004018BF(0x3FB), D_0043D9C8);
                return -1;
            }
            if (D_00449190->unk1820 == 0) {
                D_00449190->unk1828 = func_00401D69(D_0043D8D8);
            }
            result = D_00449C24(D_00449190);
            while (FreeLibrary(D_004491EC)) {
            }
            func_00402242(result);
        }
        func_00401E0A();
        break;
    }
    return 0;
}
