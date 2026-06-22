"""
quote_manager.py
Manages quote storage, rotation, last-quote persistence, and auto-start registry.
"""

import os
import sys
import winreg

# ── File paths ────────────────────────────────────────────────────────────── #
# Store all data files next to the script/exe so everything is portable.
_BASE_DIR    = os.path.dirname(os.path.abspath(sys.argv[0]))
QUOTES_FILE  = os.path.join(_BASE_DIR, "quotes.txt")
LAST_Q_FILE  = os.path.join(_BASE_DIR, "last_quote.txt")

# Registry key for auto-start
_REG_PATH    = r"Software\Microsoft\Windows\CurrentVersion\Run"
_REG_NAME    = "Quoter"


# ── Quote file helpers ────────────────────────────────────────────────────── #

def load_quotes() -> list:
    """Load saved quotes from file. Returns empty list if file doesn't exist."""
    if not os.path.exists(QUOTES_FILE):
        return []
    with open(QUOTES_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def save_quote(quote: str) -> bool:
    """Append a quote to quotes.txt. Returns True on success."""
    if not quote.strip():
        return False
    try:
        with open(QUOTES_FILE, "a", encoding="utf-8") as f:
            f.write(quote.strip() + "\n")
        return True
    except Exception:
        return False


def delete_quote(quote: str) -> bool:
    """Remove a quote from quotes.txt. Returns True on success."""
    try:
        quotes = load_quotes()
        quotes = [q for q in quotes if q != quote]
        with open(QUOTES_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(quotes) + ("\n" if quotes else ""))
        return True
    except Exception:
        return False


def get_next_quote(quotes: list, current_index: int) -> tuple:
    """Return (next_quote, new_index). Wraps around."""
    if not quotes:
        return ("", 0)
    new_index = (current_index + 1) % len(quotes)
    return (quotes[new_index], new_index)


# ── Last quote persistence ────────────────────────────────────────────────── #

def save_last_quote(quote: str):
    """Persist the currently displayed quote so it survives restarts."""
    try:
        with open(LAST_Q_FILE, "w", encoding="utf-8") as f:
            f.write(quote.strip())
    except Exception:
        pass


def load_last_quote() -> str:
    """Load the last displayed quote. Returns empty string if none saved."""
    if not os.path.exists(LAST_Q_FILE):
        return ""
    try:
        with open(LAST_Q_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


# ── Auto-start (Windows Registry) ────────────────────────────────────────── #

def _get_launch_command() -> str:
    """
    Build the command to launch Quoter.
    - If running as a PyInstaller .exe  → use the exe path directly
    - If running as a .py script        → use 'pythonw <path_to_main.py>'
      (pythonw suppresses the console window)
    """
    if getattr(sys, "frozen", False):
        # PyInstaller bundle
        return f'"{sys.executable}"'
    else:
        # Plain Python — use pythonw to hide console
        pythonw = sys.executable.replace("python.exe", "pythonw.exe")
        if not os.path.exists(pythonw):
            pythonw = sys.executable          # fallback to python.exe
        script = os.path.abspath(sys.argv[0])
        return f'"{pythonw}" "{script}"'


def is_autostart_enabled() -> bool:
    """Check if Quoter is registered in the Windows startup registry."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_PATH, 0, winreg.KEY_READ)
        winreg.QueryValueEx(key, _REG_NAME)
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return False
    except Exception:
        return False


def enable_autostart() -> bool:
    """Add Quoter to Windows startup registry. Returns True on success."""
    try:
        cmd = _get_launch_command()
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_PATH, 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, _REG_NAME, 0, winreg.REG_SZ, cmd)
        winreg.CloseKey(key)
        return True
    except Exception:
        return False


def disable_autostart() -> bool:
    """Remove Quoter from Windows startup registry. Returns True on success."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_PATH, 0, winreg.KEY_SET_VALUE)
        winreg.DeleteValue(key, _REG_NAME)
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return True   # Already removed — that's fine
    except Exception:
        return False
