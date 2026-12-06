#include "mhf/launcher.h"

// Fills the structure at 0x4491A8 and returns it.
Unk004491A8 *func_00406016(void) {
    memset(&D_004491A8, 0, sizeof(D_004491A8));
    D_004491A8.unk4 = 0x10;
    D_004491A8.unk10 = 0x10;
    D_004491A8.unk8 = D_004491D4;
    D_004491A8.unk14 = D_00449198;
    D_004491A8.unk18 = func_0040605E;
    D_004491A8.unk20 = func_0040609C;
    return &D_004491A8;
}
