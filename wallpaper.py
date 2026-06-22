"""
wallpaper.py
Renders quotes as a bitmap and sets it as the actual Windows desktop wallpaper
via SystemParametersInfo. Works naturally behind all desktop icons.
English only — uses Georgia/serif fonts via Pillow.
Requires: pip install pillow
"""

import os
import ctypes
import tempfile
from PIL import Image, ImageDraw, ImageFont

import quote_manager


# ── Win32 constants ───────────────────────────────────────────────────────── #
SPI_SETDESKWALLPAPER = 0x0014
SPI_GETDESKWALLPAPER = 0x0073
SPIF_UPDATEINIFILE   = 0x01
SPIF_SENDCHANGE      = 0x02

_WALLPAPER_PATH    = os.path.join(tempfile.gettempdir(), "quoter_wallpaper.bmp")
_original_wallpaper: str = ""


# ── Screen helpers ────────────────────────────────────────────────────────── #

def _get_screen_size() -> tuple:
    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def _get_current_wallpaper() -> str:
    buf = ctypes.create_unicode_buffer(512)
    ctypes.windll.user32.SystemParametersInfoW(SPI_GETDESKWALLPAPER, len(buf), buf, 0)
    return buf.value


def _set_wallpaper_file(path: str):
    ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, path,
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
    )


# ── Font selection ────────────────────────────────────────────────────────── #

def _find_font(size: int):
    """Return a serif Latin font for English text."""
    fonts_dir = "C:/Windows/Fonts"
    candidates = [
        "georgia.ttf",
        "cambria.ttc",
        "times.ttf",
        "arial.ttf",
    ]
    for fname in candidates:
        path = os.path.join(fonts_dir, fname)
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


# ── Text layout ───────────────────────────────────────────────────────────── #

def _compute_font_size(text: str) -> int:
    n = len(text)
    if n <= 25:  return 90
    if n <= 45:  return 72
    if n <= 70:  return 56
    if n <= 100: return 44
    if n <= 140: return 34
    return 26


def _measure(text: str, font, draw) -> int:
    """Return pixel width of a text string."""
    return draw.textbbox((0, 0), text, font=font)[2]


def _wrap_text(text: str, font, max_width: int) -> list:
    """
    Balanced word-wrap: distributes words so all lines are roughly equal
    width, centered visually. Avoids one long line + one short orphan.
    """
    words = text.split()
    if not words:
        return []

    dummy_draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))

    # First do a greedy wrap to find how many lines we need
    def greedy(words, max_w):
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if _measure(test, font, dummy_draw) <= max_w:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    greedy_lines = greedy(words, max_width)
    n_lines = len(greedy_lines)

    # Only 1 line — nothing to balance
    if n_lines <= 1:
        return greedy_lines

    # Binary-search for the smallest max_width that still fits in n_lines
    # This gives balanced lines of near-equal length
    lo, hi = max_width // (n_lines + 1), max_width
    best = greedy_lines

    for _ in range(20):  # 20 iterations is plenty
        mid = (lo + hi) // 2
        candidate = greedy(words, mid)
        if len(candidate) <= n_lines:
            best = candidate
            hi = mid
        else:
            lo = mid + 1

    return best


# ── Main render ───────────────────────────────────────────────────────────── #

def render_wallpaper(quote: str):
    """Render English quote onto a black canvas and apply as Windows wallpaper."""
    screen_w, screen_h = _get_screen_size()
    img  = Image.new("RGB", (screen_w, screen_h), color=(0, 0, 0))
    draw = ImageDraw.Draw(img)

    if not quote.strip():
        img.save(_WALLPAPER_PATH, "BMP")
        _set_wallpaper_file(_WALLPAPER_PATH)
        return

    font_size = _compute_font_size(quote)
    font      = _find_font(font_size)

    max_w = int(screen_w * 0.62)   # narrower = more balanced lines
    lines = _wrap_text(quote, font, max_w)

    # Measure each line
    line_sizes = []
    for line in lines:
        bb = draw.textbbox((0, 0), line, font=font)
        line_sizes.append((bb[2] - bb[0], bb[3] - bb[1]))

    spacing   = int(font_size * 0.35)
    total_h   = sum(h for _, h in line_sizes) + spacing * (len(lines) - 1)
    y         = (screen_h - total_h) // 2

    for i, line in enumerate(lines):
        lw, lh = line_sizes[i]
        x = (screen_w - lw) // 2
        # Drop shadow
        draw.text((x + 3, y + 3), line, font=font, fill=(55, 45, 0))
        # Gold text
        draw.text((x, y), line, font=font, fill=(255, 215, 0))
        y += lh + spacing

    img.save(_WALLPAPER_PATH, "BMP")
    _set_wallpaper_file(_WALLPAPER_PATH)


# ── Startup / teardown ────────────────────────────────────────────────────── #

def save_original_wallpaper():
    global _original_wallpaper
    _original_wallpaper = _get_current_wallpaper()


def restore_original_wallpaper():
    if _original_wallpaper:
        _set_wallpaper_file(_original_wallpaper)


# ── Public interface ──────────────────────────────────────────────────────── #

class WallpaperWindow:
    def __init__(self):
        save_original_wallpaper()

    def set_quote(self, text: str):
        render_wallpaper(text)
        quote_manager.save_last_quote(text)

    def destroy(self):
        restore_original_wallpaper()