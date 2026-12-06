#include "mhf/launcher.h"

// Releases and closes the launcher's two mutex handles.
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

// Parses the command line, then takes the role of first or second instance from
// the named mutexes. Returns 0 when the launcher must stop.
int func_00401E6F(char *line) {
    D_00449190->unk1D58 = 1;
    if (!func_00401AB5(line)) {
        return 1;
    }
    if (func_00401DA7(D_0043D8A8)) {
        D_00449190->unk1820 = 1;
    } else {
        D_00449190->unk1820 = 0;
    }
    switch (D_00449190->unk1820) {
    case 0:
        if (func_00401DA7(D_0043D8B4)) {
            return 0;
        }
        if (func_00401DA7(D_0043D8C0)) {
            func_00401894(0x10, func_004018BF(0x3EB));
            return 0;
        }
        D_00449190->unk1824 = func_00401D69(D_0043D8A8);
        if (D_00449190->unk1824 == NULL) {
            func_00401894(0x10, func_004018BF(0x3EC));
            return 0;
        }
        lstrcpy(D_00449190->unk182C, func_00401D40(D_0043D8A8));
        sprintf_s(D_00449190->unk186C, 0x40, D_0043D8D0, D_0043D8CC);
        return 1;
    case 1:
        D_00449190->unk1824 = func_00401D69(D_0043D8C0);
        if (D_00449190->unk1824 == NULL) {
            func_00401894(0x10, func_004018BF(0x3ED));
            return 0;
        }
        if (!func_00401DA7(D_0043D8D8)) {
            func_00401894(0x10, func_004018BF(0x3EE));
            return 0;
        }
        if (D_00449190->unk1D58 == 0) {
            func_00401894(0x10, func_004018BF(0x3EF));
            return 0;
        }
        lstrcpy(D_00449190->unk182C, func_00401D40(D_0043D8C0));
        sprintf_s(D_00449190->unk186C, 0x40, D_0043D8EC, D_0043D8CC, D_00449190->unk1820 + 1);
        return 1;
    default:
        func_00401894(0x10, func_004018BF(0x3F0));
        return 0;
    }
    return 1;
}
