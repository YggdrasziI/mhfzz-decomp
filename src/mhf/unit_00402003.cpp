#include "mhf/launcher.h"

#include <shellapi.h>

extern "C" {

// Copies a file of the launcher's directory, trying up to ten times.
int func_00402003(const char *from, const char *to) {
    WIN32_FIND_DATAA data;
    HANDLE handle;
    int i;

    SetCurrentDirectoryA(D_00449190->unk14);
    SetFileAttributesA(from, FILE_ATTRIBUTE_NORMAL);
    for (i = 0; i < 10; i++) {
        handle = FindFirstFileA(from, &data);
        FindClose(handle);
        if (handle == INVALID_HANDLE_VALUE) {
            break;
        }
        if (CopyFileA(from, to, FALSE)) {
            return 1;
        }
        Sleep(1000);
    }
    return 0;
}

// Deletes a file of the launcher's directory, trying up to ten times.
int func_00402091(const char *name) {
    WIN32_FIND_DATAA data;
    HANDLE handle;
    int i;

    SetCurrentDirectoryA(D_00449190->unk14);
    for (i = 0; i < 10; i++) {
        handle = FindFirstFileA(name, &data);
        FindClose(handle);
        if (handle == INVALID_HANDLE_VALUE) {
            return 1;
        }
        DeleteFileA(name);
        Sleep(1000);
    }
    return 0;
}

void func_00402100(void) {
    func_00402091(D_0043D8F8);
    func_00402091(D_0043D904);
    func_00402091(D_0043D90C);
    func_00402091(D_0043D914);
    func_00402091(D_0043D91C);
}

int func_00402135(const char *file, const char *parameters, int wait) {
    func_00401E0A();
    D_00449190->unk1824 = func_00401D69(D_0043D8B4);
    if (wait != 0) {
        DialogBoxParamA(D_00449190->unk0, MAKEINTRESOURCEA(0x66), NULL, func_00402DA5, 0);
    }
    func_00401E0A();
    return (int)ShellExecuteA(NULL, NULL, file, parameters, NULL, SW_SHOWNORMAL) >= 32;
}

int func_00402190(void) {
    func_00402003(D_0043D924, D_0043D914);
    func_00402003(D_0043D92C, D_0043D91C);
    func_00402003(D_0043D904, D_0043D924);
    func_00402003(D_0043D90C, D_0043D92C);
    DeleteFileA(D_0043D904);
    DeleteFileA(D_0043D90C);
    Sleep(500);
    return 1;
}

int func_004021EE(const char *parameters) {
    UINT id;

    if (!func_00402003(D_0043D924, D_0043D8F8)) {
        id = 0x3F1;
    } else if (!func_00402135(D_0043D8F8, parameters, 0)) {
        id = 0x3F2;
    } else {
        return 1;
    }
    func_00401894(0x10, func_004018BF(id));
    return 2;
}

}
