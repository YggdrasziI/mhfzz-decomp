#ifndef MHF_LAUNCHER_H
#define MHF_LAUNCHER_H

// Shared declarations of mhf.exe (C++: the launcher's functions have C++ linkage,
// which decides where the compiler expects exceptions). Names are addresses until proven; a field is
// named after its offset and only the fields a matching function uses exist.

#include <stdio.h>
#include <windows.h>

// The import table names lstrcat, lstrcpy, lstrcpyn, lstrlen and lstrcmp without
// the A suffix that the SDK macros add: declared here under their imported names.
extern "C" {
#undef lstrcat
#undef lstrcpy
#undef lstrcpyn
#undef lstrlen
#undef lstrcmp
WINBASEAPI LPSTR WINAPI lstrcat(LPSTR destination, LPCSTR source);
WINBASEAPI LPSTR WINAPI lstrcpy(LPSTR destination, LPCSTR source);
WINBASEAPI LPSTR WINAPI lstrcpyn(LPSTR destination, LPCSTR source, int size);
WINBASEAPI int WINAPI lstrlen(LPCSTR text);
WINBASEAPI int WINAPI lstrcmp(LPCSTR a, LPCSTR b);
}

typedef struct Launcher {
    HINSTANCE unk0;          // WinMain's instance; passed to LoadStringA as the module handle
    char pad4[8];
    int unkC;                // what WinMain does (1 to 8)
    int unk10;
    char unk14[0x800];       // directory, passed to SetCurrentDirectoryA (size: up to the next field)
    char unk814[0x800];      // string buffer (size: up to the next field)
    char unk1014[0x800];     // string buffer (size: up to the next field)
    int unk1814;             // formatted with %d
    int unk1818;
    int unk181C;
    int unk1820;
    HANDLE unk1824;          // released with ReleaseMutex, then closed
    HANDLE unk1828;          // released with ReleaseMutex, then closed
    char pad182C[0x80];
    void *unk18AC;           // function
    void *unk18B0;           // function
    void *unk18B4;           // function
    char pad18B8[0x4DC];
    int unk1D94;             // 1: mhfo-hd.dll, else mhfo.dll
    char pad1D98[0xE8];
    void *unk1E80;
    char pad1E84[0x18C];
} Launcher;                  // 0x2010 bytes (cleared by WinMain)

extern Launcher D_00447178;
extern HKL D_00449194;
extern HMODULE D_004491E8;   // mhl.dll
extern HMODULE D_004491EC;   // mhfo.dll or mhfo-hd.dll
extern int (*D_00449C24)(Launcher *launcher);   // mhDLL_Main
extern int (*D_00449C28)(Launcher *launcher);   // mhLaunchDLL_Main

extern Launcher *D_00449190;
extern char D_004491F0[0x400];
extern char D_00449710[0x104];
extern char D_00449818[];
extern const char D_0043D7F0[];   // "Monster Hunter Frontier Z"
extern const char D_0043D8A0[];   // "%s %s"
extern const char D_0043D814[];   // "/RESTAT"
extern const char D_0043D81C[];   // "/AUTOLC"
extern const char D_0043D824[];   // "/HANRES"
extern const char D_0043D844[];   // "/DMM_AUTOLC"
extern const char D_0043D894[];
extern const char D_0043D8B4[];   // "MHF_RESTART"
extern const char D_0043D8D8[];   // "MHF_MASTER_READY"
extern const char D_0043D8F8[];   // "wmhf.exe"
extern const char D_0043D904[];   // "mhf.tmp"
extern const char D_0043D90C[];   // "mhl.tmp"
extern const char D_0043D914[];   // "omhf.s"
extern const char D_0043D91C[];   // "omhl.s"
extern const char D_0043D924[];   // "mhf.exe"
extern const char D_0043D92C[];   // "mhl.dll"
extern const char D_0043D934[];   // "/RESTAT,"
extern const char D_0043D940[];   // "/DMM_REBOOT,"
extern const char D_0043D950[];   // "/SELFUP,"
extern const char D_0043D95C[];   // "/DMM_SELFUP,"
extern const char D_0043D96C[];   // ",-NETCFUP"
extern const char D_0043D978[];
extern const char D_0043D984[];   // ","
extern const char D_0043D988[];   // "%s%s"
extern const char D_0043D990[];   // "/DMM_BOOT,"
extern const char D_0043D99C[];   // "mhLaunchDLL_Main"
extern const char D_0043D9B0[];   // "mhfo.dll"
extern const char D_0043D9BC[];   // "mhfo-hd.dll"
extern const char D_0043D9C8[];   // the game's title, Shift-JIS
extern const char D_0043D9EC[];   // "mhDLL_Main"

void func_00401894(UINT type, const char *format, ...);
char *func_004018BF(UINT id);
char *func_00401D40(const char *text);
HANDLE func_00401D69(const char *text);
int func_00401DA7(const char *text);
int func_00401E6F(char *line);
void func_00401868(void);
void func_0040187A(void *unk);
void func_0040188B(void);
void *func_00406016(void);
int func_00402242(int result);
void func_0040247B(const char *text);
int func_00401E0A(void);
INT_PTR CALLBACK func_00402DA5(HWND window, UINT message, WPARAM wparam, LPARAM lparam);
int func_00402003(const char *from, const char *to);
int func_00402091(const char *name);
void func_00402100(void);
int func_00402135(const char *file, const char *parameters, int wait);
int func_00402190(void);
int func_004021EE(const char *parameters);

#endif
