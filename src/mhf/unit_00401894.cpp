#include <stdarg.h>

#include "mhf/launcher.h"

// Callback of the launcher structure.
void func_00401868(void) {
    D_00449190->unk18B8 = func_00405E40();
}

// Callback of the launcher structure.
void func_0040187A(void *unk) {
    if (unk != NULL) {
        func_004215C0(unk);
    }
}

// Callback of the launcher structure.
int func_0040188B(void *unk) {
    return func_00421890(unk);
}

#include <stdarg.h>

#include "mhf/launcher.h"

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

void func_004018EA(void) {
}
