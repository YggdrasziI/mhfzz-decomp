#include "mhf/launcher.h"

extern "C" {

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

}
