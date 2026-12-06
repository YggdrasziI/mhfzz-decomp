#include "mhf/launcher.h"

// Wrapper of the library at 0x4215A0-0x4219B0 (its messages are titled
// "GameGuard Error!"). One object, static in 0x405E60. The members are inline: each
// has a copy out of line at its address and is expanded in its callers.
class Unk00449600 {
public:
    Unk00449600(const char *name) {
        func_004215F0(name);
    }
    ~Unk00449600() {
        func_004219B0();
    }
    int func_00405D9F() {
        return func_004215A0();
    }
    void func_00405DA4(void *unk) {
        func_004215C0(unk);
    }
    int func_00405DB4() {
        return func_00421830();
    }
    int func_00405DB9(void *unk) {
        return func_00421890(unk);
    }

private:
    int unk0[2];             // size: up to the next global; never read here
};

extern Unk00449600 *D_004491E4;

void func_00405DC9(void) {
    func_004218E0(D_004491D4);
}

bool func_00406070(int message, Unk00449198 *data);

// Callback given to the library: keeps the last error message for the launcher.
BOOL CALLBACK func_00405DD5(DWORD message, DWORD argument) {
    if (!func_00406070(message, (Unk00449198 *)argument)) {
        switch (message) {
        case 0x3E9:
        case 0x3EA:
            return FALSE;
        case 0x3F3:
            D_00449190->unk18BC = 0x3F3;
            D_00449190->unk18C0 = argument;
            break;
        case 0x3F4:
            D_00449190->unk18BC = 0x3F4;
            D_00449190->unk18C0 = argument;
            break;
        case 0x3F5:
            D_00449190->unk18BC = 0x3F5;
            D_00449190->unk18C0 = argument;
            break;
        case 0x3F6:
            D_00449190->unk18BC = 0x3F6;
            D_00449190->unk18C0 = argument;
            break;
        case 0x3F7:
            D_00449190->unk18BC = 0x3F7;
            D_00449190->unk18C0 = argument;
            break;
        }
    }
    return TRUE;
}

// 1 when the library's check answers 0x755.
int func_00405E40(void) {
    return D_004491E4->func_00405DB4() == 0x755;
}

int __stdcall func_00405E50(void *unk) {
    return D_004491E4->func_00405DB9(unk);
}

// Starts the library; shows the string of its error code when it fails.
int func_00405E60(void) {
    static Unk00449600 object(D_0043DB94);
    char buffer[0x100];
    DWORD result;
    char *text;

    D_004491E4 = &object;
    result = object.func_00405D9F();
    switch (result) {
    case 0x755:
        return 1;
    case 110:
        text = func_004018BF(0x406);
        break;
    case 112:
        text = func_004018BF(0x415);
        break;
    case 114:
        text = func_004018BF(0x408);
        break;
    case 115:
        text = func_004018BF(0x407);
        break;
    case 120:
    case 124:
    case 150:
    case 153:
        text = func_004018BF(0x409);
        break;
    case 128:
        text = func_004018BF(0x412);
        break;
    case 155:
        text = func_004018BF(0x40A);
        break;
    case 170:
        text = func_004018BF(0x40B);
        break;
    case 200:
        text = func_004018BF(0x40C);
        break;
    case 230:
        text = func_004018BF(0x40F);
        break;
    case 320:
        text = func_004018BF(0x410);
        break;
    case 330:
        text = func_004018BF(0x411);
        break;
    case 340:
        text = func_004018BF(0x413);
        break;
    case 350:
        text = func_004018BF(0x40D);
        break;
    case 360:
        text = func_004018BF(0x414);
        break;
    case 380:
        text = func_004018BF(0x40E);
        break;
    default:
        text = func_004018BF(0x416);
        break;
    }
    if (text != NULL) {
        wsprintfA(buffer, D_0043DBA0, text, result);
        MessageBoxA(NULL, buffer, D_0043DBAC, MB_OK);
        return 0;
    }
    return 1;
}

void __stdcall func_00406006(void *unk) {
    D_004491E4->func_00405DA4(unk);
}

// Fills the structure at 0x4491A8 and returns it.
Unk004491A8 *func_00406016(void) {
    memset(&D_004491A8, 0, sizeof(D_004491A8));
    D_004491A8.unk4 = 0x10;
    D_004491A8.unk10 = 0x10;
    D_004491A8.unk8 = D_004491D4;
    D_004491A8.unk14 = &D_00449198;
    D_004491A8.unk18 = func_0040605E;
    D_004491A8.unk20 = func_0040609C;
    return &D_004491A8;
}

int func_0040605E(void) {
    return func_004218E0(D_004491D4) != 0;
}

// Message 0x3F9: keeps the 16 bytes received and calls the function set in 0x4491A8.
bool func_00406070(int message, Unk00449198 *data) {
    if (message != 0x3F9) {
        return false;
    }
    D_00449198 = *data;
    D_004491A8.unk1C(0);
    return true;
}

char *func_0040609C(void) {
    return func_004018BF(0x417);
}
