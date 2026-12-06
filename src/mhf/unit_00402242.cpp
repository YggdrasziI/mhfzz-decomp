#include <sstream>

#include "mhf/launcher.h"

// Acts on the value a DLL's main function returned.
int func_00402242(int result) {
    switch (result) {
    case -100:
        func_00401894(0x10, func_004018BF(0x3F6));
        break;
    case 100:
        return 0;
    case 0x66: {
        std::ostringstream stream;

        switch (D_00449190->unk181C) {
        case 1:
            stream << D_0043D934 << D_00449190->unk814 << ',' << D_00449190->unk1014 << ','
                   << D_00449190->unk1814;
            break;
        case 8:
            stream << D_0043D940 << D_00449190->unk814 << ',' << D_00449190->unk1014 << ','
                   << D_00449190->unk1814;
            break;
        default:
            stream << D_0043D814;
            break;
        }
        return func_004021EE(stream.str().c_str());
    }
    case 0x65: {
        std::ostringstream stream;

        switch (D_00449190->unk181C) {
        case 1:
            stream << D_0043D950;
            break;
        case 8:
            stream << D_0043D95C;
            break;
        default:
            stream << D_0043D950;
            break;
        }
        stream << D_00449190->unk814 << ',' << D_00449190->unk1014 << ',' << D_00449190->unk1814;
        if (D_00449190->unk1818 == 1) {
            stream << D_0043D96C;
        }
        return func_004021EE(stream.str().c_str());
    }
    }
    return 2;
}
