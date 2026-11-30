"""Small Windows helpers (ctypes only, no extra packages).

The hotkey is read by asking Windows "is this key down right now?" a few times a
second. HoldPaste installs no keyboard hook and never records what you type.
On other systems every helper here does nothing, so the code can still be imported.
"""
from __future__ import annotations

import ctypes
import os
import sys
import time
from typing import Iterable, Optional, Set, Tuple

IS_WIN = sys.platform == "win32"

VK_LSHIFT, VK_RSHIFT = 0xA0, 0xA1
VK_LCONTROL, VK_RCONTROL = 0xA2, 0xA3
VK_LMENU, VK_RMENU = 0xA4, 0xA5
DEFAULT_HOTKEY = [VK_LCONTROL, VK_LMENU]

# Keys that may not be used as the hotkey (toggles, Esc) and keys we never scan.
FORBIDDEN = {0x14, 0x90, 0x91, 0x1B}
MODIFIERS = {0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C}
# A single key must be one nobody types with: Ctrl/Alt/Shift/Win, F1-F24, Pause, PrintScreen, Menu.
SINGLE_OK = MODIFIERS | set(range(0x70, 0x88)) | {0x13, 0x2C, 0x5D}
SINGLE_KEY_HOLD_MS = 700


def valid_hotkey(keys) -> bool:
    keys = set(keys)
    if not keys or len(keys) > 2 or keys & FORBIDDEN:
        return False
    return len(keys) == 2 or keys <= SINGLE_OK
_SKIP_SCAN = {0x10, 0x11, 0x12, 0xE5, 0xE7, 0xFF}

_NAMES = {
    VK_LSHIFT: "Left Shift", VK_RSHIFT: "Right Shift",
    VK_LCONTROL: "Left Ctrl", VK_RCONTROL: "Right Ctrl",
    VK_LMENU: "Left Alt", VK_RMENU: "Right Alt",
    0x5B: "Left Win", 0x5C: "Right Win", 0x20: "Space", 0x09: "Tab",
    0x0D: "Enter", 0x08: "Backspace", 0x14: "Caps Lock", 0x1B: "Esc",
    0x2D: "Insert", 0x2E: "Delete", 0x24: "Home", 0x23: "End",
    0x21: "Page Up", 0x22: "Page Down", 0x2C: "Print Screen", 0x5D: "Menu",
    0xC0: "`", 0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".",
    0xBF: "/", 0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'",
}


def key_name(vk: int) -> str:
    if vk in _NAMES:
        return _NAMES[vk]
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk)
    if 0x70 <= vk <= 0x87:
        return f"F{vk - 0x6F}"
    if 0x60 <= vk <= 0x69:
        return f"Num {vk - 0x60}"
    return f"Key {vk:#04x}"


def hotkey_text(keys: Iterable[int]) -> str:
    return " + ".join(key_name(k) for k in keys)


if IS_WIN:
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class _MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    user32.MonitorFromPoint.restype = ctypes.c_void_p
    user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_MONITORINFO)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.GetParent.argtypes = [ctypes.c_void_p]
    user32.GetParent.restype = ctypes.c_void_p
    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = ctypes.c_void_p
    user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.MonitorFromWindow.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    user32.MonitorFromWindow.restype = ctypes.c_void_p
    user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
    user32.AttachThreadInput.restype = wintypes.BOOL
    user32.BringWindowToTop.argtypes = [ctypes.c_void_p]
    user32.BringWindowToTop.restype = wintypes.BOOL
    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.LPWSTR,
                                                    ctypes.POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    user32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    user32.SetWindowPos.restype = wintypes.BOOL
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
    user32.RegisterClipboardFormatW.restype = wintypes.UINT
    user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = ctypes.c_void_p
    user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    kernel32.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateEventW.restype = ctypes.c_void_p
    kernel32.SetEvent.argtypes = [ctypes.c_void_p]
    kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD

    _get_long = getattr(user32, "GetWindowLongPtrW", None) or user32.GetWindowLongW
    _set_long = getattr(user32, "SetWindowLongPtrW", None) or user32.SetWindowLongW
    _get_long.argtypes = [ctypes.c_void_p, ctypes.c_int]
    _get_long.restype = ctypes.c_ssize_t
    _set_long.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
    _set_long.restype = ctypes.c_ssize_t


# ---------------------------------------------------------------- keyboard
def key_down(vk: int) -> bool:
    return IS_WIN and bool(user32.GetAsyncKeyState(vk) & 0x8000)


# Number keys 1-9 (top row and numpad). Read only while the panel is open AND the user turned
# on "press 1-9 to copy" in Settings; they are never recorded.
DIGIT_KEYS = {n: (0x30 + n, 0x60 + n) for n in range(1, 10)}


def digits_down() -> Set[int]:
    if not IS_WIN:
        return set()
    return {n for n, (top, pad) in DIGIT_KEYS.items() if key_down(top) or key_down(pad)}


def pressed_keys(ignore: Iterable[int] = ()) -> Set[int]:
    """All keyboard keys held right now (mouse buttons are never included)."""
    if not IS_WIN:
        return set()
    skip = _SKIP_SCAN | set(ignore)
    return {vk for vk in range(8, 255)
            if vk not in skip and user32.GetAsyncKeyState(vk) & 0x8000}


# ------------------------------------------------------------ other windows
def parse_app_list(text: str) -> Set[str]:
    """"game.exe, MSTSC;notepad" -> {"game.exe", "mstsc.exe", "notepad.exe"} (lower case, with .exe)."""
    names = set()
    for piece in text.replace(";", ",").replace("\n", ",").split(","):
        piece = piece.strip().strip('"').lower()
        if piece:
            names.add(piece if piece.endswith(".exe") else piece + ".exe")
    return names


def foreground_window() -> int:
    """The window that has the keyboard focus right now (0 if unknown)."""
    if not IS_WIN:
        return 0
    try:
        return int(user32.GetForegroundWindow() or 0)
    except Exception:
        return 0


def focus_window(hwnd: int) -> None:
    """Give the focus back to a window (used after a small question box closes)."""
    if IS_WIN and hwnd:
        try:
            user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
        except Exception:
            pass


def bring_to_front(tk_window) -> None:
    """Make a Tk window the active one, even when another program has the focus (Windows normally
    refuses that unless the keyboard focus is shared for a moment)."""
    if not IS_WIN:
        return
    try:
        inner = tk_window.winfo_id()
        hwnd = user32.GetParent(inner) or inner
        front = user32.GetForegroundWindow()
        mine = kernel32.GetCurrentThreadId()
        theirs = user32.GetWindowThreadProcessId(front, None) if front else 0
        attached = bool(theirs and theirs != mine and user32.AttachThreadInput(mine, theirs, True))
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            if attached:
                user32.AttachThreadInput(mine, theirs, False)
    except Exception:
        pass


def _process_name(pid: int) -> str:
    handle = kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buffer = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buffer))
        if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return os.path.basename(buffer.value).lower()
        return ""
    finally:
        kernel32.CloseHandle(handle)


def foreground_info() -> Optional[Tuple[str, bool]]:
    """(program name, covers the whole screen) of the window in front, or None if unknown.

    "Covers the whole screen" is true for a window with no title bar that fills its monitor,
    which is what games and full-screen videos look like. The desktop itself does not count.
    """
    if not IS_WIN:
        return None
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        name = _process_name(int(pid.value))
        if name == "explorer.exe":
            return name, False
        rect = wintypes.RECT()
        monitor = user32.MonitorFromWindow(hwnd, 2)
        info = _MONITORINFO()
        info.cbSize = ctypes.sizeof(_MONITORINFO)
        if not (monitor and user32.GetWindowRect(hwnd, ctypes.byref(rect))
                and user32.GetMonitorInfoW(monitor, ctypes.byref(info))):
            return name, False
        m = info.rcMonitor
        covers = (rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom)
        has_title_bar = bool(_get_long(hwnd, -16) & 0x00C00000)       # GWL_STYLE, WS_CAPTION
        return name, covers and not has_title_bar
    except Exception:
        return None


# ------------------------------------------------------------------ screen
def work_area(x: int, y: int) -> Optional[Tuple[int, int, int, int]]:
    """Usable area (left, top, right, bottom) of the monitor that holds the point."""
    if not IS_WIN:
        return None
    try:
        monitor = user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)
        info = _MONITORINFO()
        info.cbSize = ctypes.sizeof(_MONITORINFO)
        if monitor and user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            r = info.rcWork
            return r.left, r.top, r.right, r.bottom
    except Exception:
        pass
    return None


def set_dpi_aware() -> None:
    if not IS_WIN:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def set_app_id(app_id: str) -> None:
    if IS_WIN:
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except Exception:
            pass


def style_overlay(tk_window) -> None:
    """Make a Tk window a tool window that is always on top and never takes focus."""
    if not IS_WIN:
        return
    try:
        inner = tk_window.winfo_id()
        hwnd = user32.GetParent(inner) or inner
        style = _get_long(hwnd, -20)  # GWL_EXSTYLE
        style |= 0x08000000 | 0x00000080 | 0x00000008  # NOACTIVATE | TOOLWINDOW | TOPMOST
        _set_long(hwnd, -20, style)
        # TOPMOST, no move, no size, no activate, frame changed
        user32.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010 | 0x0020)
        try:  # rounded corners on Windows 11 (ignored elsewhere)
            value = ctypes.c_int(2)
            ctypes.WinDLL("dwmapi").DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd), 33, ctypes.byref(value), 4)
        except Exception:
            pass
    except Exception:
        pass


# --------------------------------------------------------------- clipboard
def _open_clipboard(tries: int = 15) -> bool:
    for _ in range(tries):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.02)
    return False


def _put(fmt: int, payload: bytes) -> bool:
    handle = kernel32.GlobalAlloc(0x0002, len(payload))  # GMEM_MOVEABLE
    if not handle:
        return False
    pointer = kernel32.GlobalLock(handle)
    if not pointer:
        kernel32.GlobalFree(handle)
        return False
    ctypes.memmove(pointer, payload, len(payload))
    kernel32.GlobalUnlock(handle)
    if not user32.SetClipboardData(fmt, handle):
        kernel32.GlobalFree(handle)
        return False
    return True


def set_clipboard_text(text: str, private: bool = False) -> bool:
    """Put text on the clipboard. `private` keeps it out of Windows clipboard history."""
    if not IS_WIN:
        return False
    data = text.encode("utf-16-le") + b"\x00\x00"
    if not _open_clipboard():
        return False
    try:
        user32.EmptyClipboard()
        ok = _put(13, data)  # CF_UNICODETEXT
        if ok and private:
            zero = b"\x00\x00\x00\x00"
            for name in ("ExcludeClipboardContentFromMonitorProcessing",
                         "CanIncludeInClipboardHistory", "CanUploadToCloudClipboard"):
                fmt = user32.RegisterClipboardFormatW(name)
                if fmt:
                    _put(fmt, zero)
        return ok
    finally:
        user32.CloseClipboard()


def read_clipboard_text(limit: int = 100_000, tries: int = 15) -> Optional[str]:
    """The text on the clipboard ('' if there is none), or None when the clipboard was busy."""
    if not IS_WIN:
        return ""
    if not _open_clipboard(tries):
        return None
    try:
        handle = user32.GetClipboardData(13)        # CF_UNICODETEXT
        if not handle:
            return ""
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            return ""
        try:
            return ctypes.wstring_at(pointer)[:limit]
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def get_clipboard_text(limit: int = 100_000) -> str:
    """The text on the clipboard right now ('' if there is none)."""
    return read_clipboard_text(limit) or ""


def clipboard_is_private() -> bool:
    """True when the program that copied asked Windows to keep it out of history (password managers do)."""
    if not IS_WIN:
        return False
    fmt = user32.RegisterClipboardFormatW("ExcludeClipboardContentFromMonitorProcessing")
    return bool(fmt and user32.IsClipboardFormatAvailable(fmt))


def clipboard_sequence() -> int:
    return int(user32.GetClipboardSequenceNumber()) if IS_WIN else 0


def clear_clipboard() -> None:
    if IS_WIN and _open_clipboard():
        try:
            user32.EmptyClipboard()
        finally:
            user32.CloseClipboard()


# --------------------------------------------------------- single instance
class SingleInstance:
    """Only one HoldPaste runs. A second start asks the first one to show its window."""

    def __init__(self, name: str) -> None:
        self.ok = True
        self._event = None
        if not IS_WIN:
            return
        ctypes.set_last_error(0)
        self._mutex = kernel32.CreateMutexW(None, False, f"Local\\{name}.lock")
        already = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS
        self._event = kernel32.CreateEventW(None, False, False, f"Local\\{name}.show")
        if already:
            self.ok = False
            if self._event:
                kernel32.SetEvent(self._event)

    def show_requested(self) -> bool:
        return bool(IS_WIN and self.ok and self._event
                    and kernel32.WaitForSingleObject(self._event, 0) == 0)


# ---------------------------------------------------------------- autostart
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _autostart_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --background'
    exe = sys.executable
    pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return f'"{pythonw if os.path.exists(pythonw) else exe}" -m holdpaste --background'


def autostart_enabled(name: str) -> bool:
    if not IS_WIN:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
            winreg.QueryValueEx(key, name)
            return True
    except OSError:
        return False


def set_autostart(name: str, enable: bool) -> bool:
    if not IS_WIN:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enable:
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, _autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False
