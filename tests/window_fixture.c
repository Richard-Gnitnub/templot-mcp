/* Synthetic UI for the disposable Wine desktop test. */
#define UNICODE
#include <windows.h>

enum { TEST_BUTTON = 101 };

static LRESULT CALLBACK window_proc(HWND window, UINT message, WPARAM w, LPARAM l)
{
    if (message == WM_COMMAND && LOWORD(w) == TEST_BUTTON && HIWORD(w) == BN_CLICKED) {
        SetWindowTextW(window, L"Clicked");
        return 0;
    }
    if (message == WM_DESTROY) {
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(window, message, w, l);
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE previous, LPSTR command, int show)
{
    (void)previous;
    (void)command;
    (void)show;
    WNDCLASSW cls = {0};
    cls.lpfnWndProc = window_proc;
    cls.hInstance = instance;
    cls.hCursor = LoadCursorW(NULL, IDC_ARROW);
    cls.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    cls.lpszClassName = L"BridgeTestWindow";
    if (!RegisterClassW(&cls)) return 1;

    HWND window = CreateWindowW(cls.lpszClassName, L"Welcome test window",
                                WS_CAPTION | WS_SYSMENU, 0, 0, 1280, 900,
                                NULL, NULL, instance, NULL);
    if (!window) return 2;
    HWND button = CreateWindowW(L"BUTTON", L"Test button",
                                WS_CHILD | WS_VISIBLE | BS_PUSHBUTTON,
                                520, 390, 240, 80, window, (HMENU)TEST_BUTTON,
                                instance, NULL);
    if (!button) return 3;
    ShowWindow(window, SW_SHOW);
    UpdateWindow(window);
    SetFocus(button);

    MSG msg;
    int result;
    while ((result = GetMessageW(&msg, NULL, 0, 0)) > 0) {
        /* Check before dispatch so Escape works with either control focused. */
        if (msg.message == WM_KEYDOWN && msg.wParam == VK_ESCAPE) {
            SetWindowTextW(window, L"Escaped");
            continue;
        }
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return result < 0 ? 4 : 0;
}
