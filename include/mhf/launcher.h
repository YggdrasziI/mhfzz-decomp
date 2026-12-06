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
    char pad4[0x10];
    char unk14[0x800];       // directory, passed to SetCurrentDirectoryA (size: up to the next field)
    char unk814[0x800];      // string buffer (size: up to the next field)
    char unk1014[0x810];     // string buffer (size: up to the next field)
    HANDLE unk1824;          // released with ReleaseMutex, then closed
    HANDLE unk1828;          // released with ReleaseMutex, then closed
} Launcher;

extern Launcher *D_00449190;
extern char D_004491F0[0x400];
extern char D_00449710[0x104];
extern char D_00449818[];
extern const char D_0043D7F0[];   // "Monster Hunter Frontier Z"
extern const char D_0043D8A0[];   // "%s %s"
extern const char D_0043D8B4[];   // "MHF_RESTART"
extern const char D_0043D8F8[];   // "wmhf.exe"
extern const char D_0043D904[];   // "mhf.tmp"
extern const char D_0043D90C[];   // "mhl.tmp"
extern const char D_0043D914[];   // "omhf.s"
extern const char D_0043D91C[];   // "omhl.s"
extern const char D_0043D924[];   // "mhf.exe"
extern const char D_0043D92C[];   // "mhl.dll"

void func_00401894(UINT type, const char *format, ...);
char *func_004018BF(UINT id);
char *func_00401D40(const char *text);
HANDLE func_00401D69(const char *text);
int func_00401DA7(const char *text);
int func_00401E0A(void);
INT_PTR CALLBACK func_00402DA5(HWND window, UINT message, WPARAM wparam, LPARAM lparam);
int func_00407B7B(char *buffer, unsigned int size, const char *format, ...);

#ifdef __cplusplus
}
#endif

#endif
