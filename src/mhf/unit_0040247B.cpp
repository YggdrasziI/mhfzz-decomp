#include "mhf/launcher.h"

extern "C" {

void func_0040247B(const char *text) {
    char parameters[0x400];

    func_00402190();
    func_00407B7B(parameters, 0x400, D_0043D978, text, D_00449190->unk814, D_00449190->unk1014,
                  D_00449190->unk1814);
    if (D_00449190->unk1818 == 1) {
        lstrcat(parameters, D_0043D984);
        lstrcat(parameters, D_0043D894);
    }
    if (!func_00402135(D_0043D924, parameters, 1)) {
        func_00401894(0x10, func_004018BF(0x3F3));
    }
}

}
