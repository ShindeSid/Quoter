import sys

if sys.platform != "win32":
    print("Quoter requires Windows.")
    sys.exit(1)

import threading
import customtkinter as ctk
from PIL import Image, ImageDraw
import pystray
import win32gui
import win32con

from wallpaper import WallpaperWindow
from control_panel import ControlPanel

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

HWND_TOPMOST = -1
SWP_FLAGS    = win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE


def _pin_topmost(hwnd):
    try:
        win32gui.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_FLAGS)
    except Exception:
        pass


def _make_tray_image():
    """Create a small gold ring icon for the system tray."""
    img  = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([2, 2, 62, 62], fill=(255, 215, 0))
    draw.ellipse([14, 14, 50, 50], fill=(15, 15, 15))
    return img


def main():
    root     = ctk.CTk()
    wallpaper = WallpaperWindow()
    panel    = ControlPanel(root, wallpaper)

    root.update_idletasks()
    hwnd = root.winfo_id()
    _pin_topmost(hwnd)

    import quote_manager
    if not quote_manager.load_last_quote():
        default = "Be still. The world will wait."
        root.after(2500, lambda: wallpaper.set_quote(default))

    # ── System tray ──────────────────────────────────────────────────── #
    tray_image = _make_tray_image()

    def show_panel(icon, item):
        root.after(0, lambda: (root.deiconify(), root.lift(), root.focus_force()))

    def next_quote(icon, item):
        root.after(0, panel._tray_next_quote)

    def exit_app(icon, item):
        icon.stop()
        root.after(0, panel._shutdown)

    tray_menu = pystray.Menu(
        pystray.MenuItem("Show Panel", show_panel, default=True),
        pystray.MenuItem("Next Quote",  next_quote),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Exit Quoter", exit_app),
    )

    tray_icon = pystray.Icon("Quoter", tray_image, "Quoter", tray_menu)
    panel.set_tray_icon(tray_icon)

    threading.Thread(target=tray_icon.run, daemon=True).start()

    # ── Keep window on top ───────────────────────────────────────────── #
    def _repin():
        try:
            if root.wm_state() != "iconic":
                _pin_topmost(hwnd)
            root.after(1000, _repin)
        except Exception:
            pass

    root.after(1000, _repin)
    root.mainloop()
    tray_icon.stop()


if __name__ == "__main__":
    main()
