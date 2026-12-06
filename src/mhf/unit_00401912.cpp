#include <mbstring.h>
#include <stdlib.h>
#include <string.h>

#include "mhf/launcher.h"

// Reads the command (first word of the command line) into the launcher's state.
// Returns 1 when the word is a command.
int func_00401912(const char *text) {
    D_00449190->unkC = 0;
    if (lstrlen(text) > 0) {
        if (lstrcmp(text, D_0043D80C) == 0) {
            D_00449190->unkC = 1;
        } else if (lstrcmp(text, D_0043D814) == 0) {
            D_00449190->unkC = 2;
        } else if (lstrcmp(text, D_0043D81C) == 0) {
            D_00449190->unkC = 3;
        } else if (lstrcmp(text, D_0043D824) == 0) {
            D_00449190->unkC = 4;
        } else if (lstrcmp(text, D_0043D82C) == 0) {
            D_00449190->unkC = 5;
        } else if (lstrcmp(text, D_0043D838) == 0) {
            D_00449190->unkC = 6;
        } else if (lstrcmp(text, D_0043D844) == 0) {
            D_00449190->unkC = 7;
        } else if (lstrcmp(text, D_0043D850) == 0) {
            D_00449190->unkC = 8;
        } else if (lstrcmp(text, D_0043D85C) == 0) {
            D_00449190->unk10 |= 6;
            D_00449190->unkC = 9;
        } else if (lstrcmp(text, D_0043D864) == 0) {
            D_00449190->unk10 |= 4;
        }
        if (D_00449190->unkC != 0) {
            return 1;
        }
    }
    return 0;
}

// Stores a word of the command line in the first (kind 0) or second (kind 1) string
// of the launcher; a word of 0x80 characters or more goes to the second.
int func_00401A51(const char *text, int kind) {
    int length;

    length = lstrlen(text);
    if (length < 0x800) {
        if (length >= 0x80) {
            kind = 1;
        }
        switch (kind) {
        case 0:
            if (!func_00401912(text)) {
                lstrcpy(D_00449190->unk814, text);
                return 1;
            }
            break;
        case 1:
            if (length >= 0x80) {
                lstrcpy(D_00449190->unk1014, text);
                return 1;
            }
            break;
        }
    }
    return 0;
}

// Parses the command line into the launcher's state.
int func_00401AB5(char *line) {
    char command[0x10];
    char option[0x10];
    int index;
    unsigned char *context;
    unsigned char *token;
    Launcher *launcher;
    int value;
    char *destination;

    memset(command, 0, sizeof(command));
    launcher = D_00449190;
    launcher->unkC = 0;
    launcher->unk10 = 0;
    launcher->unk1818 = 0;
    launcher->unk181C = 0;
    memset(option, 0, sizeof(option));
    memset(launcher->unk814, 0, 0x800);
    memset(launcher->unk1014, 0, 0x800);
    if (lstrlen(line) > 0) {
        index = 0;
        context = NULL;
        token = _mbstok_s((unsigned char *)line, (const unsigned char *)D_0043D874, &context);
        D_00449190->unk1814 = 1;
        while (token != NULL) {
            switch (index) {
            case 0:
                if (func_00401912((char *)token)) {
                    lstrcpy(command, (char *)token);
                } else {
                    func_00401A51((char *)token, 0);
                }
                break;
            case 1:
                if (D_00449190->unkC >= 5 && D_00449190->unkC <= 8) {
                    if (_mbsstr(token, (const unsigned char *)D_0043D878) != NULL) {
                        token += 0xB;
                    }
                    destination = D_00449190->unk814;
                copy:
                    lstrcpyn(destination, (char *)token, 0x7FF);
                } else if (!func_00401A51((char *)token, 1)) {
                    if (lstrlen((char *)token) < 0x800) {
                        lstrcpy(D_00449190->unk814, (char *)token);
                    }
                }
                break;
            case 2:
                if (D_00449190->unkC >= 5 && D_00449190->unkC <= 8) {
                    if (_mbsstr(token, (const unsigned char *)D_0043D884) != NULL) {
                        token += 0xF;
                    }
                    destination = D_00449190->unk1014;
                    goto copy;
                } else if (!func_00401A51((char *)token, 1)) {
                    if (lstrlen((char *)token) < 0x800) {
                        lstrcpy(D_00449190->unk1014, (char *)token);
                    }
                }
                break;
            case 3:
                D_00449190->unk1814 = atoi((char *)token);
                break;
            case 4:
                if (lstrlen((char *)token) < 0x10) {
                    lstrcpy(option, (char *)token);
                }
                break;
            }
            token = _mbstok_s(NULL, (const unsigned char *)D_0043D874, &context);
            index++;
        }
    }
    if (lstrlen(option) > 0 && lstrcmp(option, D_0043D894) == 0) {
        D_00449190->unk1818 = 1;
    }
    if (D_00449190->unkC >= 5 && D_00449190->unkC <= 8) {
        D_00449190->unk181C = 8;
    } else if (lstrlen(D_00449190->unk1014) >= 0x80) {
        D_00449190->unk181C = 1;
    }
    value = D_00449190->unkC;
    if (value == 0 || (value > 2 && (value <= 5 || value == 7 || value == 9))) {
        return 1;
    }
    return 0;
}
