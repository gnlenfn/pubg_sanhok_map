import logging
import platform
import tkinter as tk


def configure(root, icon):
    # Window setup for transparency and fullscreen
    root.attributes("-topmost", True)
    root.overrideredirect(True) # Remove window borders

    # Set Window Icon (Taskbar)
    try:
        root.iconbitmap(str(icon))
    except tk.TclError:
        logging.debug("Window icon unavailable", exc_info=True)

    # Windows Click-Through & Focus Settings
    set_click_through(root)

    # Mac-specific transparency
    if platform.system() == 'Darwin':
        root.wm_attributes("-transparent", True)
        root.config(bg='systemTransparent')
    else:
        # Windows fallback
        root.wm_attributes("-transparentcolor", "black")
        root.config(bg='black')


def set_click_through(root):
    if platform.system() != "Windows":
        return
    import ctypes
    from ctypes import wintypes

    api = ctypes.WinDLL("user32", use_last_error=True)
    api.GetParent.argtypes = [wintypes.HWND]
    api.GetParent.restype = wintypes.HWND
    api.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    api.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.LONG]
    hwnd = api.GetParent(root.winfo_id())
    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())
    # GWL_EXSTYLE: layered, transparent and non-activating.
    ctypes.set_last_error(0)
    style = api.GetWindowLongW(hwnd, -20)
    if not style and ctypes.get_last_error():
        raise ctypes.WinError(ctypes.get_last_error())
    ctypes.set_last_error(0)
    if not api.SetWindowLongW(hwnd, -20, style | 0x80000 | 0x20 | 0x08000000) and ctypes.get_last_error():
        raise ctypes.WinError(ctypes.get_last_error())
