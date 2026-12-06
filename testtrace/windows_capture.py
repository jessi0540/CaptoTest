"""Cursor y último clic opcionales para capturas de Windows."""
import ctypes
import os
import threading
from ctypes import wintypes

from PIL import Image


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class CURSORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("hCursor", wintypes.HANDLE), ("ptScreenPos", POINT)]


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD),
                ("yHotspot", wintypes.DWORD), ("hbmMask", wintypes.HBITMAP),
                ("hbmColor", wintypes.HBITMAP)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class MOUSEHOOK(ctypes.Structure):
    _fields_ = [("pt", POINT), ("mouseData", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


def _windows_dlls():
    if os.name != "nt":
        raise RuntimeError("La captura del cursor solo está disponible en Windows.")
    return ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("gdi32", use_last_error=True)


def draw_cursor(image, monitor):
    """Superpone el cursor activo respetando su punto de acceso y el monitor."""
    user, gdi = _windows_dlls()
    user.GetCursorInfo.argtypes = [ctypes.POINTER(CURSORINFO)]
    user.GetCursorInfo.restype = wintypes.BOOL
    user.GetIconInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(ICONINFO)]
    user.GetIconInfo.restype = wintypes.BOOL
    user.GetDC.argtypes = [wintypes.HWND]
    user.GetDC.restype = wintypes.HDC
    user.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user.DrawIconEx.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.HANDLE,
                                ctypes.c_int, ctypes.c_int, wintypes.UINT, wintypes.HANDLE, wintypes.UINT]
    user.DrawIconEx.restype = wintypes.BOOL
    gdi.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi.CreateCompatibleDC.restype = wintypes.HDC
    gdi.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
                                     ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
    gdi.CreateDIBSection.restype = wintypes.HBITMAP
    gdi.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
    gdi.SelectObject.restype = wintypes.HANDLE
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]
    gdi.DeleteDC.argtypes = [wintypes.HDC]

    cursor = CURSORINFO()
    cursor.cbSize = ctypes.sizeof(cursor)
    if not user.GetCursorInfo(ctypes.byref(cursor)):
        raise ctypes.WinError(ctypes.get_last_error())
    if not cursor.flags & 1:
        return image
    icon = ICONINFO()
    if not user.GetIconInfo(cursor.hCursor, ctypes.byref(icon)):
        raise ctypes.WinError(ctypes.get_last_error())
    screen_dc = memory_dc = bitmap = old_bitmap = None
    try:
        screen_dc = user.GetDC(None)
        if not screen_dc:
            raise ctypes.WinError(ctypes.get_last_error())
        memory_dc = gdi.CreateCompatibleDC(screen_dc)
        if not memory_dc:
            raise ctypes.WinError(ctypes.get_last_error())
        width, height = image.size
        info = BITMAPINFO()
        info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = -height
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        bits = ctypes.c_void_p()
        bitmap = gdi.CreateDIBSection(memory_dc, ctypes.byref(info), 0, ctypes.byref(bits), None, 0)
        if not bitmap or not bits.value:
            raise ctypes.WinError(ctypes.get_last_error())
        old_bitmap = gdi.SelectObject(memory_dc, bitmap)
        if not old_bitmap or old_bitmap == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        raw = image.convert("RGB").tobytes("raw", "BGRX")
        ctypes.memmove(bits, raw, len(raw))
        x = cursor.ptScreenPos.x - monitor["left"] - icon.xHotspot
        y = cursor.ptScreenPos.y - monitor["top"] - icon.yHotspot
        if not user.DrawIconEx(memory_dc, x, y, cursor.hCursor, 0, 0, 0, None, 3):
            raise ctypes.WinError(ctypes.get_last_error())
        return Image.frombytes("RGB", image.size, ctypes.string_at(bits, len(raw)), "raw", "BGRX")
    finally:
        if old_bitmap and memory_dc:
            gdi.SelectObject(memory_dc, old_bitmap)
        if bitmap:
            gdi.DeleteObject(bitmap)
        if memory_dc:
            gdi.DeleteDC(memory_dc)
        if screen_dc:
            user.ReleaseDC(None, screen_dc)
        if icon.hbmMask:
            gdi.DeleteObject(icon.hbmMask)
        if icon.hbmColor:
            gdi.DeleteObject(icon.hbmColor)


class MouseTracker:
    """Registra solo la posición del último clic externo mientras está activado."""
    def __init__(self):
        self.position = None
        self.thread = None
        self.thread_id = None
        self.ready = threading.Event()
        self.error = None

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.ready.clear()
        self.error = None
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        if not self.ready.wait(5):
            raise RuntimeError("No se pudo iniciar el seguimiento del clic.")
        if self.error:
            raise RuntimeError(f"No se pudo iniciar el seguimiento del clic: {self.error}")

    def stop(self):
        if self.thread and self.thread.is_alive() and self.thread_id:
            user, _ = _windows_dlls()
            user.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            user.PostThreadMessageW.restype = wintypes.BOOL
            if not user.PostThreadMessageW(self.thread_id, 0x0012, 0, 0):
                raise ctypes.WinError(ctypes.get_last_error())
            self.thread.join(timeout=5)
            if self.thread.is_alive():
                raise RuntimeError("No se pudo detener el seguimiento del clic.")

    def _run(self):
        hook = None
        try:
            user, _ = _windows_dlls()
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.GetCurrentThreadId.restype = wintypes.DWORD
            callback_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
            user.SetWindowsHookExW.argtypes = [ctypes.c_int, callback_type, wintypes.HINSTANCE, wintypes.DWORD]
            user.SetWindowsHookExW.restype = wintypes.HANDLE
            user.CallNextHookEx.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
            user.CallNextHookEx.restype = ctypes.c_ssize_t
            user.UnhookWindowsHookEx.argtypes = [wintypes.HANDLE]
            user.WindowFromPoint.argtypes = [POINT]
            user.WindowFromPoint.restype = wintypes.HWND
            user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
            user.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
            user.GetMessageW.restype = ctypes.c_int
            user.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT,
                                          wintypes.UINT, wintypes.UINT]

            def on_mouse(code, message, data):
                if code >= 0 and message in (0x0201, 0x0204, 0x0207):
                    event = ctypes.cast(data, ctypes.POINTER(MOUSEHOOK)).contents
                    owner = wintypes.DWORD()
                    window = user.WindowFromPoint(event.pt)
                    user.GetWindowThreadProcessId(window, ctypes.byref(owner))
                    if owner.value != os.getpid():
                        self.position = (event.pt.x, event.pt.y)
                return user.CallNextHookEx(hook, code, message, data)

            callback = callback_type(on_mouse)
            self.thread_id = kernel.GetCurrentThreadId()
            message = wintypes.MSG()
            user.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)
            hook = user.SetWindowsHookExW(14, callback, None, 0)
            if not hook:
                raise ctypes.WinError(ctypes.get_last_error())
            self.ready.set()
            while True:
                result = user.GetMessageW(ctypes.byref(message), None, 0, 0)
                if result == 0:
                    break
                if result == -1:
                    raise ctypes.WinError(ctypes.get_last_error())
                user.TranslateMessage(ctypes.byref(message))
                user.DispatchMessageW(ctypes.byref(message))
        except (OSError, RuntimeError) as exc:
            self.error = exc
            self.ready.set()
        finally:
            if hook:
                user.UnhookWindowsHookEx(hook)


class PrintScreenHotkey:
    """Registra Impr Pant sin reemplazar otros atajos ya registrados."""
    def __init__(self, on_press):
        self.on_press = on_press
        self.thread = None
        self.thread_id = None
        self.ready = threading.Event()
        self.error = None

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.ready.clear()
        self.error = None
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        if not self.ready.wait(5):
            raise RuntimeError("No se pudo iniciar el atajo Impr Pant.")
        if self.error:
            raise RuntimeError(f"No se pudo registrar Impr Pant: {self.error}") from self.error

    def stop(self):
        if self.thread and self.thread.is_alive() and self.thread_id:
            user, _ = _windows_dlls()
            user.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            user.PostThreadMessageW.restype = wintypes.BOOL
            if not user.PostThreadMessageW(self.thread_id, 0x0012, 0, 0):
                raise ctypes.WinError(ctypes.get_last_error())
            self.thread.join(timeout=5)
            if self.thread.is_alive():
                raise RuntimeError("No se pudo detener el atajo Impr Pant.")

    def _run(self):
        registered = False
        try:
            user, _ = _windows_dlls()
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.GetCurrentThreadId.restype = wintypes.DWORD
            user.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
            user.RegisterHotKey.restype = wintypes.BOOL
            user.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
            user.UnregisterHotKey.restype = wintypes.BOOL
            user.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
            user.GetMessageW.restype = ctypes.c_int
            user.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT,
                                          wintypes.UINT, wintypes.UINT]
            self.thread_id = kernel.GetCurrentThreadId()
            message = wintypes.MSG()
            user.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)
            if not user.RegisterHotKey(None, 1, 0x4000, 0x2C):
                raise ctypes.WinError(ctypes.get_last_error())
            registered = True
            self.ready.set()
            while True:
                result = user.GetMessageW(ctypes.byref(message), None, 0, 0)
                if result == 0:
                    break
                if result == -1:
                    raise ctypes.WinError(ctypes.get_last_error())
                if message.message == 0x0312 and message.wParam == 1:
                    self.on_press()
        except (OSError, RuntimeError) as exc:
            self.error = exc
            self.ready.set()
        finally:
            if registered:
                user.UnregisterHotKey(None, 1)
