#include <stdarg.h>

#include "mhf/launcher.h"

// Brings a window to the foreground, whatever the foreground lock says.
void func_00402A20(HWND window) {
    DWORD foreground;
    DWORD timeout;
    DWORD thread;

    foreground = GetWindowThreadProcessId(GetForegroundWindow(), NULL);
    thread = GetWindowThreadProcessId(window, NULL);
    AttachThreadInput(thread, foreground, TRUE);
    SystemParametersInfoA(SPI_GETFOREGROUNDLOCKTIMEOUT, 0, &timeout, 0);
    SystemParametersInfoA(SPI_SETFOREGROUNDLOCKTIMEOUT, 0, NULL, 0);
    SetForegroundWindow(window);
    SystemParametersInfoA(SPI_SETFOREGROUNDLOCKTIMEOUT, 0, (PVOID)timeout, 0);
    AttachThreadInput(thread, foreground, FALSE);
}

// Creates (message 3) or deletes (message 4) the two fonts of the dialog.
void func_00402A95(int message, HWND window) {
    HDC dc;
    int i;

    switch (message) {
    case 3:
        memset(D_00449188, 0, sizeof(D_00449188));
        dc = GetDC(window);
        D_00449188[0] = CreateFontA(GetDeviceCaps(dc, LOGPIXELSY) * -10 / 72, 0, 0, 0, 500, 0, 0, 0, 0, 0, 0, 4,
                                    0x31, func_004018BF(0x3E9));
        D_00449188[1] = CreateFontA(GetDeviceCaps(dc, LOGPIXELSY) * -19 / 72, 0, 0, 0, 900, 0, 0, 0, SHIFTJIS_CHARSET,
                                    0, 0, 4, 0x31, func_004018BF(0x3E8));
        ReleaseDC(window, dc);
        break;
    case 4:
        for (i = 0; i < 2; i++) {
            if (D_00449188[i] != NULL) {
                DeleteObject(D_00449188[i]);
            }
        }
        break;
    }
}

// Draws a formatted text centred in a window, with one of the two fonts.
void func_00402B70(HWND window, int font, int color, const char *format, ...) {
    RECT rect;
    HDC dc;
    HGDIOBJ old;
    va_list args;

    va_start(args, format);
    wvsprintfA(D_00449608, format, args);
    dc = GetDC(window);
    GetClientRect(window, &rect);
    SetBkMode(dc, TRANSPARENT);
    SetBkColor(dc, 0);
    SetTextColor(dc, D_00444EC0[color]);
    old = SelectObject(dc, D_00449188[font]);
    DrawTextA(dc, D_00449608, -1, &rect, DT_CENTER | DT_WORDBREAK);
    SelectObject(dc, old);
    ReleaseDC(window, dc);
}

// Centres a window on the desktop with the given size and brings it forward.
void func_00402C1E(HWND window, int width, int height) {
    RECT rect;
    RECT desktop;

    GetWindowRect(GetDesktopWindow(), &desktop);
    GetWindowRect(window, &rect);
    SetWindowPos(window, HWND_TOPMOST, desktop.right / 2 - width / 2, desktop.bottom / 2 - height / 2, width, height,
                 SWP_SHOWWINDOW);
    func_00402A20(window);
}

// Loads the dialog's bitmap into a memory device context and sizes the window on it.
void func_00402C98(HWND window) {
    BITMAP bitmap;
    HDC dc;

    memset(&D_00447164, 0, sizeof(D_00447164));
    D_00447160 = &D_00447164;
    dc = GetDC(window);
    D_00447160->unk0 = LoadBitmapA(D_00449190->unk0, MAKEINTRESOURCEA(0x67));
    GetObjectA(D_00447160->unk0, sizeof(bitmap), &bitmap);
    D_00447160->unkC = bitmap.bmWidth;
    D_00447160->unk10 = bitmap.bmHeight;
    D_00447160->unk8 = CreateCompatibleDC(dc);
    D_00447160->unk4 = SelectObject(D_00447160->unk8, D_00447160->unk0);
    ReleaseDC(window, dc);
    func_00402C1E(window, D_00447160->unkC, D_00447160->unk10);
}

// Releases what 0x402C98 made.
void func_00402D39(void) {
    DeleteObject(SelectObject(D_00447160->unk8, D_00447160->unk4));
    DeleteDC(D_00447160->unk8);
}

// Copies the bitmap to the window.
void func_00402D60(HWND window) {
    HDC dc;

    dc = GetDC(window);
    if (dc != NULL && D_00447160->unk8 != NULL) {
        BitBlt(dc, 0, 0, D_00447160->unkC, D_00447160->unk10, D_00447160->unk8, 0, 0, SRCCOPY);
    }
    ReleaseDC(window, dc);
}

// Procedure of the dialog 0x66: a bitmap with a blinking text, closed by a timer.
INT_PTR CALLBACK func_00402DA5(HWND window, UINT message, WPARAM wparam, LPARAM lparam) {
    switch (message) {
    case WM_DESTROY:
        KillTimer(window, 100);
        func_00402A95(4, window);
        func_00402D39();
        EndDialog(window, 1);
        return 1;
    case WM_INITDIALOG:
        func_00402C98(window);
        func_00402A95(3, window);
        D_00449C1C = 0;
        D_00449C20 = 0;
        SetTimer(window, 100, 500, NULL);
        return 0;
    case WM_TIMER:
        D_00449C20 ^= 1;
        if (D_00449C1C++ > 8) {
            DestroyWindow(window);
        }
    case WM_PAINT:
        func_00402D60(window);
        func_00402B70(window, 1, D_00449C20 ? 4 : 7, func_004018BF(0x3EA));
        break;
    }
    return 0;
}
