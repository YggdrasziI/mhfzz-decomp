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
    int unkC;                // command of the command line (1 to 9, 0: none), what WinMain does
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
    char unk182C[0x40];      // name made from the mutex name by 0x401D40
    char unk186C[0x40];      // settings file name ("mhf.ini", "mhf2.ini")
    void (*unk18AC)(void *unk);    // 0x40187A
    void (*unk18B0)(void);         // 0x401868
    int (*unk18B4)(void *unk);     // 0x40188B
    int unk18B8;             // result of 0x405E40
    int unk18BC;             // message received by 0x405DD5
    int unk18C0;             // its argument
    char pad18C4[0x494];
    int unk1D58;
    char pad1D5C[0x38];
    int unk1D94;             // 1: mhfo-hd.dll, else mhfo.dll
    char pad1D98[0xE8];
    struct Unk004491A8 *unk1E80;   // made by 0x406016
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
extern const char D_0043D80C[];   // "/SELFUP"
extern const char D_0043D814[];   // "/RESTAT"
extern const char D_0043D81C[];   // "/AUTOLC"
extern const char D_0043D824[];   // "/HANRES"
extern const char D_0043D82C[];   // "/DMM_BOOT"
extern const char D_0043D838[];   // "/DMM_SELFUP"
extern const char D_0043D844[];   // "/DMM_AUTOLC"
extern const char D_0043D850[];   // "/DMM_REBOOT"
extern const char D_0043D85C[];   // "/NPGE"
extern const char D_0043D864[];   // "/NP_MHFO_TEST"
extern const char D_0043D874[];   // " ,"
extern const char D_0043D878[];   // "/viewer_id="
extern const char D_0043D884[];   // "/onetime_token="
extern const char D_0043D894[];   // "-NETCFUP"
extern const char D_0043D8A8[];   // "MHF_MASTER"
extern const char D_0043D8B4[];   // "MHF_RESTART"
extern const char D_0043D8C0[];   // "MHF_SLAVE"
extern const char D_0043D8CC[];   // "mhf"
extern const char D_0043D8D0[];   // "%s.ini"
extern const char D_0043D8D8[];   // "MHF_MASTER_READY"
extern const char D_0043D8EC[];   // "%s%d.ini"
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
int func_00401912(const char *text);
int func_00401A51(const char *text, int kind);
int func_00401AB5(char *line);
char *func_00401D40(const char *text);
HANDLE func_00401D69(const char *text);
int func_00401DA7(const char *text);
int func_00401E6F(char *line);
void func_00401868(void);
void func_0040187A(void *unk);
int func_0040188B(void *unk);
void func_004018EA(void);
int func_00405E40(void);
int func_00405E60(void);
// Library at 0x4215A0-0x4219B0: C functions (a C++ caller gets no exception frame).
extern "C" {
int func_004215A0(void);
void func_004215C0(void *unk);
void func_004215F0(const char *name);
int func_00421830(void);
int func_00421890(void *unk);
int func_004218E0(void *unk);
void func_004219B0(void);
}
extern const char D_0043DB94[];   // "MonsterHJP"
extern const char D_0043DBA0[];   // "[%s]\n(%lu)"
extern const char D_0043DBAC[];   // "GameGuard Error!"

// What 0x406016 fills and returns; WinMain stores it in the launcher.
typedef struct Unk004491A8 {
    int unk0;
    int unk4;
    void *unk8;
    int unkC;
    int unk10;
    void *unk14;
    int (*unk18)(void);      // 0x40605E
    void (*unk1C)(int unk);  // called by 0x406070; set outside the launcher
    char *(*unk20)(void);    // 0x40609C
} Unk004491A8;               // 0x24 bytes (cleared by 0x406016)

extern Unk004491A8 D_004491A8;
// 16 bytes copied by 0x406070 from the argument of the message 0x3F9.
typedef struct Unk00449198 {
    int unk0[4];
} Unk00449198;

extern Unk00449198 D_00449198;
extern char D_004491D4[];
int func_0040605E(void);
char *func_0040609C(void);
Unk004491A8 *func_00406016(void);

// The bitmap of the dialog 0x66 and its memory device context.
typedef struct Unk00447164 {
    HBITMAP unk0;
    HGDIOBJ unk4;            // what the device context held before the bitmap
    HDC unk8;
    int unkC;                // width
    int unk10;               // height
} Unk00447164;

extern Unk00447164 *D_00447160;
extern Unk00447164 D_00447164;
extern HFONT D_00449188[2];
extern char D_00449608[];          // text drawn by 0x402B70
extern COLORREF D_00444EC0[];
extern int D_00449C1C;             // timer ticks of the dialog
extern int D_00449C20;             // blink state of the dialog text

void func_00402A20(HWND window);
void func_00402A95(int message, HWND window);
void func_00402B70(HWND window, int font, int color, const char *format, ...);
void func_00402C1E(HWND window, int width, int height);
void func_00402C98(HWND window);
void func_00402D39(void);
void func_00402D60(HWND window);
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
