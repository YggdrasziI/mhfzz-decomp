#include "mhf/launcher.h"

extern "C" {

// Builds "<game name> <text>" in a shared buffer and returns the buffer.
char *func_00401D40(const char *text) {
    func_00407B7B(D_00449710, 0x104, D_0043D8A0, D_0043D7F0, text);
    return D_00449710;
}

}
