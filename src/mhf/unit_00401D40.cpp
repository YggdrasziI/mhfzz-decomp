#include "mhf/launcher.h"

extern "C" {

// Builds "<game name> <text>" in a shared buffer and returns the buffer.
char *func_00401D40(const char *text) {
    func_00407B7B(D_00449710, 0x104, D_0043D8A0, D_0043D7F0, text);
    return D_00449710;
}

// Creates the named mutex; NULL when it already existed.
HANDLE func_00401D69(const char *text) {
    HANDLE handle;

    handle = CreateMutexA(NULL, FALSE, func_00401D40(text));
    if (GetLastError() == ERROR_ALREADY_EXISTS) {
        ReleaseMutex(handle);
        CloseHandle(handle);
        return NULL;
    }
    return handle;
}

// Tells whether the named mutex exists.
int func_00401DA7(const char *text) {
    char name[0x104];
    HANDLE handle;

    func_00407B7B(name, 0x104, D_0043D8A0, D_0043D7F0, text);
    handle = OpenMutexA(MUTEX_ALL_ACCESS, FALSE, name);
    if (handle == NULL) {
        return 0;
    }
    CloseHandle(handle);
    return 1;
}

}
