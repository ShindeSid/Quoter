import sys

if sys.platform != "win32":
    print("Quoter requires Windows.")
    sys.exit(1)

import tkinter as tk
import win32gui
import win32con
from wallpaper import WallpaperWindow
from control_panel import ControlPanel

HWND_TOPMOST = -1
SWP_FLAGS    = win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE


def _pin_topmost(hwnd):
    try:
        win32gui.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_FLAGS)
    except Exception:
        pass


def main():
    root      = tk.Tk()
    wallpaper = WallpaperWindow()
    panel     = ControlPanel(root, wallpaper)

    root.update_idletasks()
    hwnd = root.winfo_id()
    _pin_topmost(hwnd)

    import quote_manager
    if not quote_manager.load_last_quote():
        default = "Be still. The world will wait."
        root.after(2500, lambda: wallpaper.set_quote(default))

    def _repin():
        try:
            if root.wm_state() != "iconic":
                _pin_topmost(hwnd)
            root.after(1000, _repin)
        except Exception:
            pass

    root.after(1000, _repin)
    root.mainloop()


if __name__ == "__main__":
    main()