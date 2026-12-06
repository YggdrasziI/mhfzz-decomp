#ifndef MHF_LAUNCHER_H
#define MHF_LAUNCHER_H

// Shared declarations of mhf.exe. Names are addresses until proven; a field is
// named after its offset and only the fields a matching function uses exist.

#include <windows.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct Launcher {
    HINSTANCE unk0;          // passed to LoadStringA as the module handle
    char pad4[0x1820];
    HANDLE unk1824;          // released with ReleaseMutex, then closed
    HANDLE unk1828;          // released with ReleaseMutex, then closed
} Launcher;

extern Launcher *D_00449190;
extern char D_004491F0[0x400];
extern char D_00449710[0x104];
extern char D_00449818[];
extern const char D_0043D7F0[];   // "Monster Hunter Frontier Z"
extern const char D_0043D8A0[];   // "%s %s"

int func_00407B7B(char *buffer, unsigned int size, const char *format, ...);

#ifdef __cplusplus
}
#endif

#endif
