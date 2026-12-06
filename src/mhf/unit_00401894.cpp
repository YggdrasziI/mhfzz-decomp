#include <stdarg.h>

#include "mhf/launcher.h"

extern "C" {

// Formats a message and shows it in a message box titled with the game's name.
void func_00401894(UINT type, const char *format, ...) {
    va_list args;

    va_start(args, format);
    wvsprintfA(D_00449818, format, args);
    MessageBoxA(NULL, D_00449818, D_0043D7F0, type);
}

// Loads a string resource into a shared buffer and returns the buffer.
char *func_004018BF(UINT id) {
    D_004491F0[0] = 0;
    LoadStringA(D_00449190->unk0, id, D_004491F0, 0x400);
    return D_004491F0;
}

}
