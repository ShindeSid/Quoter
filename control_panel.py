"""
control_panel.py
Control panel for Quoter — English only.
"""

import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

import quote_manager
import ai_engine

# ── Rotation interval options ─────────────────────────────────────────────── #
ROTATE_INTERVALS = {
    "15 minutes":  15 * 60 * 1000,
    "30 minutes":  30 * 60 * 1000,
    "1 hour":      60 * 60 * 1000,
    "3 hours":  3 * 60 * 60 * 1000,
}

# ── Colour palette ────────────────────────────────────────────────────────── #
GOLD    = "#FFD700"
DARK    = "#0f0f0f"
PANEL   = "#1a1a1a"
GREY    = "#aaaaaa"
DIMGREY = "#555555"


class ControlPanel:

    def __init__(self, root: ctk.CTk, wallpaper):
        self.root      = root
        self.wallpaper = wallpaper
        self.tray_icon = None

        # State
        self.saved_quotes        = quote_manager.load_quotes()
        self.rotate_index        = 0
        self.rotate_job          = None
        self.auto_rotate         = tk.BooleanVar(value=False)
        self.auto_start          = tk.BooleanVar(value=quote_manager.is_autostart_enabled())
        self.rotate_interval_var = tk.StringVar(value="1 hour")

        self._configure_root()
        self._build_ui()
        self._restore_last_quote()

    def set_tray_icon(self, icon):
        self.tray_icon = icon

    # ------------------------------------------------------------------ #
    #  Window setup                                                        #
    # ------------------------------------------------------------------ #

    def _configure_root(self):
        self.root.title("Quoter")
        w, h = 620, 720
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x  = (sw - w) // 2
        y  = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.configure(fg_color=DARK)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------ #
    #  UI                                                                  #
    # ------------------------------------------------------------------ #

    def _build_ui(self):
        # Title
        ctk.CTkLabel(self.root, text="✦  QUOTER",
                     font=ctk.CTkFont("Georgia", 22, "bold"),
                     text_color=GOLD).pack(pady=(20, 2))
        ctk.CTkLabel(self.root, text="Minimal wallpaper quotes",
                     font=ctk.CTkFont("Georgia", 10),
                     text_color=DIMGREY).pack(pady=(0, 10))

        # Tabs
        self.tabs = ctk.CTkTabview(
            self.root, width=580, height=590,
            fg_color=PANEL,
            segmented_button_fg_color=DARK,
            segmented_button_selected_color=GOLD,
            segmented_button_selected_hover_color="#e6c200",
            segmented_button_unselected_color=DARK,
            segmented_button_unselected_hover_color=PANEL,
            text_color="#0f0f0f",
            text_color_disabled=DIMGREY,
        )
        self.tabs.pack(padx=16, pady=4, fill="both", expand=True)

        for name in ("Quote", "Library", "AI", "Settings"):
            self.tabs.add(name)

        self._build_quote_tab()
        self._build_library_tab()
        self._build_ai_tab()
        self._build_settings_tab()

        # Status bar
        self.status = ctk.CTkLabel(
            self.root,
            text=f"{len(self.saved_quotes)} quote(s) saved",
            font=ctk.CTkFont("Georgia", 9),
            text_color="#333333",
        )
        self.status.pack(pady=(4, 8))

    # ── Quote tab ─────────────────────────────────────────────────────── #

    def _build_quote_tab(self):
        tab = self.tabs.tab("Quote")

        self._section_label(tab, "Quote Text")

        self.quote_entry = ctk.CTkTextbox(
            tab, height=120, width=540,
            font=ctk.CTkFont("Georgia", 12),
            fg_color=DARK,
            text_color="#eeeeee",
            border_color="#2a2a2a",
            border_width=1,
            wrap="word",
        )
        self.quote_entry.pack(padx=8, pady=4)

        btn_frame = ctk.CTkFrame(tab, fg_color="transparent")
        btn_frame.pack(pady=8)

        ctk.CTkButton(
            btn_frame, text="Update Wallpaper", command=self._update_wallpaper,
            font=ctk.CTkFont("Georgia", 10, "bold"),
            fg_color=GOLD, text_color=DARK, hover_color="#e6c200",
            width=160, height=36,
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            btn_frame, text="Save Quote", command=self._save_quote,
            font=ctk.CTkFont("Georgia", 10, "bold"),
            fg_color=PANEL, text_color=GOLD, hover_color="#2a2a2a",
            border_width=1, border_color=GOLD,
            width=120, height=36,
        ).pack(side="left", padx=6)

        self._section_label(tab, "Auto-Rotate")

        rotate_row = ctk.CTkFrame(tab, fg_color="transparent")
        rotate_row.pack(anchor="w", padx=8)

        ctk.CTkCheckBox(
            rotate_row,
            text="Rotate quotes every",
            variable=self.auto_rotate,
            command=self._toggle_rotation,
            font=ctk.CTkFont("Georgia", 10),
            text_color=GREY,
            fg_color=GOLD, hover_color="#e6c200",
            checkmark_color=DARK,
        ).pack(side="left")

        ctk.CTkOptionMenu(
            rotate_row,
            values=list(ROTATE_INTERVALS.keys()),
            variable=self.rotate_interval_var,
            font=ctk.CTkFont("Georgia", 10),
            fg_color=PANEL,
            button_color="#2a2a2a",
            button_hover_color="#3a3a3a",
            text_color=GOLD,
            dropdown_fg_color=PANEL,
            dropdown_text_color=GOLD,
            dropdown_hover_color="#2a2a2a",
            width=130,
        ).pack(side="left", padx=(10, 0))

    # ── Library tab ───────────────────────────────────────────────────── #

    def _build_library_tab(self):
        tab = self.tabs.tab("Library")

        self._section_label(tab, "Saved Quotes")

        self.library_frame = ctk.CTkScrollableFrame(
            tab, width=540, height=470,
            fg_color=DARK,
            scrollbar_button_color="#2a2a2a",
            scrollbar_button_hover_color="#3a3a3a",
        )
        self.library_frame.pack(padx=8, pady=4)

        self._refresh_library()

    def _refresh_library(self):
        for widget in self.library_frame.winfo_children():
            widget.destroy()

        if not self.saved_quotes:
            ctk.CTkLabel(
                self.library_frame,
                text="No saved quotes yet.\nGo to the Quote tab to save some.",
                font=ctk.CTkFont("Georgia", 10),
                text_color=DIMGREY,
                justify="center",
            ).pack(pady=40)
            return

        for quote in self.saved_quotes:
            row = ctk.CTkFrame(self.library_frame, fg_color=PANEL, corner_radius=6)
            row.pack(fill="x", pady=3, padx=4)

            ctk.CTkLabel(
                row, text=quote,
                font=ctk.CTkFont("Georgia", 10),
                text_color="#dddddd",
                wraplength=370,
                justify="left",
                anchor="w",
            ).pack(side="left", padx=10, pady=8, fill="x", expand=True)

            ctk.CTkButton(
                row, text="Apply", width=56, height=28,
                font=ctk.CTkFont("Georgia", 9),
                fg_color=PANEL, text_color=GOLD,
                hover_color="#2a2a2a",
                border_width=1, border_color=GOLD,
                command=lambda q=quote: self._apply_saved(q),
            ).pack(side="right", padx=(4, 4), pady=6)

            ctk.CTkButton(
                row, text="✕", width=28, height=28,
                font=ctk.CTkFont("Georgia", 9),
                fg_color=PANEL, text_color="#666666",
                hover_color="#3a1a1a",
                command=lambda q=quote: self._delete_quote(q),
            ).pack(side="right", padx=(0, 4), pady=6)

    # ── AI tab ────────────────────────────────────────────────────────── #

    def _build_ai_tab(self):
        tab = self.tabs.tab("AI")

        self._section_label(tab, "AI Suggest (Gemini)")

        ai_row = ctk.CTkFrame(tab, fg_color="transparent")
        ai_row.pack(fill="x", padx=8, pady=4)

        self.ai_entry = ctk.CTkEntry(
            ai_row,
            placeholder_text="enter a topic…",
            font=ctk.CTkFont("Georgia", 11),
            fg_color=DARK,
            text_color="#eeeeee",
            placeholder_text_color=DIMGREY,
            border_color="#2a2a2a",
            height=36,
        )
        self.ai_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            ai_row, text="Suggest", command=self._request_ai,
            font=ctk.CTkFont("Georgia", 10, "bold"),
            fg_color=PANEL, text_color=GOLD,
            hover_color="#2a2a2a",
            border_width=1, border_color=GOLD,
            width=90, height=36,
        ).pack(side="left")

        self.ai_status = ctk.CTkLabel(
            tab, text="",
            font=ctk.CTkFont("Georgia", 9, "italic"),
            text_color=DIMGREY,
        )
        self.ai_status.pack(pady=(4, 2))

        self.suggestions_frame = ctk.CTkScrollableFrame(
            tab, width=540, height=390,
            fg_color=DARK,
            scrollbar_button_color="#2a2a2a",
        )
        self.suggestions_frame.pack(padx=8, pady=4)

    # ── Settings tab ──────────────────────────────────────────────────── #

    def _build_settings_tab(self):
        tab = self.tabs.tab("Settings")

        self._section_label(tab, "General")

        ctk.CTkCheckBox(
            tab,
            text="Start Quoter automatically when Windows starts",
            variable=self.auto_start,
            command=self._toggle_autostart,
            font=ctk.CTkFont("Georgia", 10),
            text_color=GREY,
            fg_color=GOLD, hover_color="#e6c200",
            checkmark_color=DARK,
        ).pack(anchor="w", padx=12, pady=4)

        self._section_label(tab, "Gemini API Key")

        key_row = ctk.CTkFrame(tab, fg_color="transparent")
        key_row.pack(fill="x", padx=8, pady=4)

        self.key_entry = ctk.CTkEntry(
            key_row,
            placeholder_text="paste Gemini API key here…",
            font=ctk.CTkFont("Georgia", 10),
            fg_color=DARK,
            text_color=DIMGREY,
            placeholder_text_color=DIMGREY,
            border_color="#2a2a2a",
            height=36,
        )
        self.key_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        existing = ai_engine.load_api_key()
        if existing:
            self.key_entry.insert(0, existing[:8] + "…" + existing[-4:])

        ctk.CTkButton(
            key_row, text="Save Key", command=self._save_api_key,
            font=ctk.CTkFont("Georgia", 10, "bold"),
            fg_color=PANEL, text_color=GOLD,
            hover_color="#2a2a2a",
            border_width=1, border_color=GOLD,
            width=90, height=36,
        ).pack(side="left")

        ctk.CTkLabel(
            tab, text="Get a free key at  ai.google.dev",
            font=ctk.CTkFont("Georgia", 8),
            text_color="#333333",
        ).pack(anchor="w", padx=12, pady=(4, 0))

    # ------------------------------------------------------------------ #
    #  Widget helpers                                                      #
    # ------------------------------------------------------------------ #

    def _section_label(self, parent, text: str):
        ctk.CTkLabel(parent, text=text.upper(),
                     font=ctk.CTkFont("Georgia", 8, "bold"),
                     text_color="#3a3a3a").pack(anchor="w", padx=8, pady=(14, 2))

    # ------------------------------------------------------------------ #
    #  Startup — restore last quote                                        #
    # ------------------------------------------------------------------ #

    def _restore_last_quote(self):
        last = quote_manager.load_last_quote()
        if last:
            self.quote_entry.delete("1.0", "end")
            self.quote_entry.insert("1.0", last)
            self.root.after(2500, lambda: self._apply_startup_quote(last))

    def _apply_startup_quote(self, quote: str):
        self.wallpaper.set_quote(quote)
        self._set_status("Restored last quote.")
        self.root.lift()
        self.root.focus_force()

    # ------------------------------------------------------------------ #
    #  Actions                                                             #
    # ------------------------------------------------------------------ #

    def _get_input(self) -> str:
        return self.quote_entry.get("1.0", "end").strip()

    def _update_wallpaper(self):
        text = self._get_input()
        if not text:
            messagebox.showwarning("Empty", "Please enter a quote first.")
            return
        self.wallpaper.set_quote(text)
        self._set_status("Wallpaper updated.")

    def _save_quote(self):
        text = self._get_input()
        if not text:
            messagebox.showwarning("Empty", "Nothing to save.")
            return
        if text in self.saved_quotes:
            self._set_status("Already saved.")
            return
        if quote_manager.save_quote(text):
            self.saved_quotes.append(text)
            self._refresh_library()
            self._set_status(f"{len(self.saved_quotes)} quote(s) saved.")
        else:
            messagebox.showerror("Error", "Could not write to quotes.txt.")

    def _apply_saved(self, quote: str):
        self.wallpaper.set_quote(quote)
        self.quote_entry.delete("1.0", "end")
        self.quote_entry.insert("1.0", quote)
        self._set_status("Wallpaper updated.")

    def _delete_quote(self, quote: str):
        if quote_manager.delete_quote(quote):
            self.saved_quotes = [q for q in self.saved_quotes if q != quote]
            self._refresh_library()
            self._set_status(f"{len(self.saved_quotes)} quote(s) saved.")
        else:
            messagebox.showerror("Error", "Could not update quotes.txt.")

    # ── Auto-rotate ───────────────────────────────────────────────────── #

    def _toggle_rotation(self):
        if self.auto_rotate.get():
            if not self.saved_quotes:
                messagebox.showwarning("No Quotes", "Save some quotes first.")
                self.auto_rotate.set(False)
                return
            self._rotate_next()
        else:
            self._cancel_rotation()
            self._set_status("Auto-rotate off.")

    def _rotate_next(self):
        if not self.auto_rotate.get():
            return
        quote, self.rotate_index = quote_manager.get_next_quote(
            self.saved_quotes, self.rotate_index)
        if quote:
            self.wallpaper.set_quote(quote)
            self._set_status(f"Rotating — {self.rotate_index + 1}/{len(self.saved_quotes)}")
        interval_ms = ROTATE_INTERVALS.get(self.rotate_interval_var.get(), 3_600_000)
        self.rotate_job = self.root.after(interval_ms, self._rotate_next)

    def _cancel_rotation(self):
        if self.rotate_job:
            self.root.after_cancel(self.rotate_job)
            self.rotate_job = None

    def _tray_next_quote(self):
        """Called from the system tray 'Next Quote' menu item."""
        if not self.saved_quotes:
            return
        quote, self.rotate_index = quote_manager.get_next_quote(
            self.saved_quotes, self.rotate_index)
        if quote:
            self.wallpaper.set_quote(quote)

    # ── AI ────────────────────────────────────────────────────────────── #

    def _request_ai(self):
        topic = self.ai_entry.get().strip()
        if not topic:
            messagebox.showwarning("Empty", "Enter a topic first.")
            return

        for w in self.suggestions_frame.winfo_children():
            w.destroy()
        self.ai_status.configure(text="⏳ Generating quotes…")

        ai_engine.generate_quotes(
            prompt         = topic,
            callback       = self._on_ai_ok,
            error_callback = self._on_ai_err,
        )

    def _on_ai_ok(self, quotes):
        self.root.after(0, lambda: self._show_suggestions(quotes))

    def _on_ai_err(self, err):
        self.root.after(0, lambda: self.ai_status.configure(text=f"⚠ {err[:70]}"))

    def _show_suggestions(self, quotes):
        for w in self.suggestions_frame.winfo_children():
            w.destroy()

        if not quotes:
            self.ai_status.configure(text="No quotes returned.")
            return

        self.ai_status.configure(text="✓ Click Apply to set a quote as your wallpaper.")

        for quote in quotes:
            card = ctk.CTkFrame(self.suggestions_frame, fg_color=PANEL, corner_radius=6)
            card.pack(fill="x", pady=4, padx=4)

            ctk.CTkLabel(
                card, text=quote,
                font=ctk.CTkFont("Georgia", 11),
                text_color=GOLD,
                wraplength=420,
                justify="left",
                anchor="w",
            ).pack(side="left", padx=12, pady=10, fill="x", expand=True)

            ctk.CTkButton(
                card, text="Apply", width=64, height=28,
                font=ctk.CTkFont("Georgia", 9, "bold"),
                fg_color=GOLD, text_color=DARK, hover_color="#e6c200",
                command=lambda q=quote: self._apply_suggestion(q),
            ).pack(side="right", padx=8, pady=8)

    def _apply_suggestion(self, quote: str):
        self.wallpaper.set_quote(quote)
        self.quote_entry.delete("1.0", "end")
        self.quote_entry.insert("1.0", quote)
        self._set_status("Applied from AI suggestion.")

    # ── Auto-start ────────────────────────────────────────────────────── #

    def _toggle_autostart(self):
        if self.auto_start.get():
            ok = quote_manager.enable_autostart()
            if ok:
                self._set_status("✓ Quoter will start with Windows.")
            else:
                self.auto_start.set(False)
                messagebox.showerror("Error",
                    "Could not write to registry.\n"
                    "Try running as Administrator once to enable auto-start.")
        else:
            ok = quote_manager.disable_autostart()
            if ok:
                self._set_status("Auto-start disabled.")
            else:
                self.auto_start.set(True)
                messagebox.showerror("Error", "Could not remove registry entry.")

    # ── API Key ───────────────────────────────────────────────────────── #

    def _save_api_key(self):
        key = self.key_entry.get().strip()
        if not key:
            messagebox.showwarning("Empty", "Please paste your API key first.")
            return
        if "…" in key:
            self._set_status("Key already saved.")
            return
        ai_engine.save_api_key(key)
        self.key_entry.delete(0, "end")
        self.key_entry.configure(text_color=DIMGREY)
        self.key_entry.insert(0, key[:8] + "…" + key[-4:])
        self._set_status("✓ API key saved.")

    # ------------------------------------------------------------------ #
    #  Utilities                                                           #
    # ------------------------------------------------------------------ #

    def _set_status(self, msg: str):
        self.status.configure(text=msg)

    def _on_close(self):
        """Hide to tray instead of quitting."""
        self.root.withdraw()

    def _shutdown(self):
        """Full exit — called from tray menu."""
        self._cancel_rotation()
        self.wallpaper.destroy()
        self.root.destroy()
        self.root      = root
        self.wallpaper = wallpaper

        # State
        self.saved_quotes = quote_manager.load_quotes()
        self.rotate_index = 0
        self.rotate_job   = None
        self.auto_rotate  = tk.BooleanVar(value=False)
        self.auto_start   = tk.BooleanVar(value=quote_manager.is_autostart_enabled())

        self._configure_root()
        self._build_ui()
        self._restore_last_quote()

    # ------------------------------------------------------------------ #
    #  Window setup                                                        #
    # ------------------------------------------------------------------ #

    def _configure_root(self):
        self.root.title("Quoter")

        # Window size
        w, h = 620, 720

        # Calculate center of screen
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x  = (sw - w) // 2
        y  = (sh - h) // 2

        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#0f0f0f")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------ #
    #  UI                                                                  #
    # ------------------------------------------------------------------ #

    def _build_ui(self):
        P = dict(padx=16, pady=5)

        # Title
        tk.Label(self.root, text="✦ QUOTER",
                 font=("Georgia", 18, "bold"),
                 fg="#FFD700", bg="#0f0f0f").pack(pady=(20, 2))
        tk.Label(self.root, text="Minimal wallpaper quotes",
                 font=("Georgia", 8), fg="#555555", bg="#0f0f0f").pack(pady=(0, 14))

        # ── Quote input ───────────────────────────────────────────────── #
        self._section("Quote Text")
        self.quote_entry = tk.Text(
            self.root, height=5, width=58,
            font=("Georgia", 12),
            bg="#1a1a1a", fg="#eeeeee",
            insertbackground="#FFD700",
            relief="flat", bd=10, wrap="word",
        )
        self.quote_entry.pack(padx=16, pady=6)

        # ── Main buttons ──────────────────────────────────────────────── #
        bf = tk.Frame(self.root, bg="#0f0f0f")
        bf.pack(pady=4)
        self._btn(bf, "Update Wallpaper", self._update_wallpaper, "#FFD700", "#0f0f0f").pack(side="left", padx=6)
        self._btn(bf, "Save Quote",       self._save_quote,       "#222222", "#FFD700").pack(side="left", padx=6)

        # ── Auto-rotate ───────────────────────────────────────────────── #
        self._section("Auto-Rotate")
        tk.Checkbutton(
            self.root,
            text="Rotate saved quotes every 1 hour",
            variable=self.auto_rotate, command=self._toggle_rotation,
            font=("Georgia", 9), fg="#aaaaaa", bg="#0f0f0f",
            selectcolor="#1a1a1a",
            activebackground="#0f0f0f", activeforeground="#FFD700",
        ).pack(pady=2)

        # ── AI suggestions ────────────────────────────────────────────── #
        self._section("AI Suggest (Gemini)")
        ai_row = tk.Frame(self.root, bg="#0f0f0f")
        ai_row.pack(fill="x", **P)

        self.ai_entry = tk.Entry(
            ai_row, font=("Georgia", 10),
            bg="#1a1a1a", fg="#888888",
            insertbackground="#FFD700",
            relief="flat", bd=6,
        )
        self.ai_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._placeholder(self.ai_entry, "enter a topic…")

        self._btn(ai_row, "Suggest", self._request_ai, "#1a1a1a", "#FFD700").pack(side="left")

        self.ai_status = tk.Label(self.root, text="",
                                  font=("Georgia", 8, "italic"),
                                  fg="#555555", bg="#0f0f0f")
        self.ai_status.pack()

        self.suggestions_box = tk.Listbox(
            self.root, height=3,
            font=("Georgia", 10),
            bg="#1a1a1a", fg="#FFD700",
            selectbackground="#FFD700", selectforeground="#0f0f0f",
            relief="flat", bd=8, activestyle="none",
        )
        self.suggestions_box.pack(fill="x", **P)
        self.suggestions_box.bind("<<ListboxSelect>>", self._apply_suggestion)

        # ── Settings ──────────────────────────────────────────────────── #
        self._section("Settings")
        tk.Checkbutton(
            self.root,
            text="Start Quoter automatically when Windows starts",
            variable=self.auto_start, command=self._toggle_autostart,
            font=("Georgia", 9), fg="#aaaaaa", bg="#0f0f0f",
            selectcolor="#1a1a1a",
            activebackground="#0f0f0f", activeforeground="#FFD700",
        ).pack(pady=2)

        # ── API Key ───────────────────────────────────────────────────── #
        self._section("Gemini API Key")
        key_row = tk.Frame(self.root, bg="#0f0f0f")
        key_row.pack(fill="x", padx=16, pady=4)

        self.key_entry = tk.Entry(
            key_row, font=("Georgia", 9),
            bg="#1a1a1a", fg="#888888",
            insertbackground="#FFD700",
            relief="flat", bd=6, show="",
        )
        self.key_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._placeholder(self.key_entry, "paste Gemini API key here…")

        # Load existing key into box if saved
        existing = ai_engine.load_api_key()
        if existing:
            self.key_entry.delete(0, "end")
            self.key_entry.config(fg="#555555")
            self.key_entry.insert(0, existing[:8] + "…" + existing[-4:])
            self.key_entry._hint = self.key_entry.get()

        self._btn(key_row, "Save Key", self._save_api_key, "#1a1a1a", "#FFD700").pack(side="left")

        # ── Status bar ────────────────────────────────────────────────── #
        self.status = tk.Label(self.root, text=f"{len(self.saved_quotes)} quote(s) saved",
                               font=("Georgia", 8), fg="#333333", bg="#0f0f0f")
        self.status.pack(pady=(10, 6))

    # ------------------------------------------------------------------ #
    #  Widget helpers                                                      #
    # ------------------------------------------------------------------ #

    def _section(self, text: str):
        tk.Label(self.root, text=text.upper(),
                 font=("Georgia", 7, "bold"),
                 fg="#3a3a3a", bg="#0f0f0f"
                 ).pack(anchor="w", padx=16, pady=(10, 1))

    @staticmethod
    def _btn(parent, text, cmd, bg, fg):
        return tk.Button(
            parent, text=text, command=cmd,
            font=("Georgia", 9, "bold"),
            bg=bg, fg=fg, relief="flat", bd=0,
            padx=14, pady=7, cursor="hand2",
            activebackground="#FFD700", activeforeground="#0f0f0f",
        )

    def _placeholder(self, entry: tk.Entry, hint: str):
        entry.insert(0, hint)

        def _on_focus_in(e):
            if entry.get() == hint:
                entry.delete(0, "end")
                entry.config(fg="#eeeeee")

        def _on_focus_out(e):
            if not entry.get().strip():
                entry.insert(0, hint)
                entry.config(fg="#888888")

        entry.bind("<FocusIn>",  _on_focus_in)
        entry.bind("<FocusOut>", _on_focus_out)
        entry._hint = hint

    def _is_placeholder(self, entry: tk.Entry) -> bool:
        return entry.get() == getattr(entry, "_hint", None)

    # ------------------------------------------------------------------ #
    #  Startup — restore last quote                                        #
    # ------------------------------------------------------------------ #

    def _restore_last_quote(self):
        last = quote_manager.load_last_quote()
        if last:
            self.quote_entry.delete("1.0", "end")
            self.quote_entry.insert("1.0", last)
            self.root.after(2500, lambda: self._apply_startup_quote(last))

    def _apply_startup_quote(self, quote: str):
        self.wallpaper.set_quote(quote)
        self._set_status("Restored last quote.")
        self.root.lift()
        self.root.focus_force()

    # ------------------------------------------------------------------ #
    #  Actions                                                             #
    # ------------------------------------------------------------------ #

    def _get_input(self) -> str:
        return self.quote_entry.get("1.0", "end").strip()

    def _update_wallpaper(self):
        text = self._get_input()
        if not text:
            messagebox.showwarning("Empty", "Please enter a quote first.")
            return
        self.wallpaper.set_quote(text)
        self._set_status("Wallpaper updated.")

    def _save_quote(self):
        text = self._get_input()
        if not text:
            messagebox.showwarning("Empty", "Nothing to save.")
            return
        if text in self.saved_quotes:
            self._set_status("Already saved.")
            return
        if quote_manager.save_quote(text):
            self.saved_quotes.append(text)
            self._set_status(f"{len(self.saved_quotes)} quote(s) saved.")
        else:
            messagebox.showerror("Error", "Could not write to quotes.txt.")

    # ── Auto-rotate ─────────────────────────────────────────────────── #

    def _toggle_rotation(self):
        if self.auto_rotate.get():
            if not self.saved_quotes:
                messagebox.showwarning("No Quotes", "Save some quotes first.")
                self.auto_rotate.set(False)
                return
            self._rotate_next()
        else:
            self._cancel_rotation()
            self._set_status("Auto-rotate off.")

    def _rotate_next(self):
        if not self.auto_rotate.get():
            return
        quote, self.rotate_index = quote_manager.get_next_quote(
            self.saved_quotes, self.rotate_index)
        if quote:
            self.wallpaper.set_quote(quote)
            self._set_status(f"Rotating — {self.rotate_index + 1}/{len(self.saved_quotes)}")
        self.rotate_job = self.root.after(ROTATE_INTERVAL_MS, self._rotate_next)

    def _cancel_rotation(self):
        if self.rotate_job:
            self.root.after_cancel(self.rotate_job)
            self.rotate_job = None

    # ── AI ───────────────────────────────────────────────────────────── #

    def _request_ai(self):
        if self._is_placeholder(self.ai_entry):
            messagebox.showwarning("Empty", "Enter a topic first.")
            return
        topic = self.ai_entry.get().strip()
        if not topic:
            messagebox.showwarning("Empty", "Enter a topic first.")
            return

        self.suggestions_box.delete(0, "end")
        self.ai_status.config(text="⏳ Generating quotes…")

        ai_engine.generate_quotes(
            prompt         = topic,
            callback       = self._on_ai_ok,
            error_callback = self._on_ai_err,
        )

    def _on_ai_ok(self, quotes):
        self.root.after(0, lambda: self._show_suggestions(quotes))

    def _on_ai_err(self, err):
        self.root.after(0, lambda: self.ai_status.config(text=f"⚠ {err[:70]}"))

    def _show_suggestions(self, quotes):
        self.suggestions_box.delete(0, "end")
        if not quotes:
            self.ai_status.config(text="No quotes returned.")
            return
        for q in quotes:
            self.suggestions_box.insert("end", q)
        self.ai_status.config(text="✓ Click a suggestion to apply it.")

    def _apply_suggestion(self, event=None):
        sel = self.suggestions_box.curselection()
        if not sel:
            return
        quote = self.suggestions_box.get(sel[0])
        self.wallpaper.set_quote(quote)
        self.quote_entry.delete("1.0", "end")
        self.quote_entry.insert("1.0", quote)
        self._set_status("Applied from AI suggestion.")

    # ── Auto-start ───────────────────────────────────────────────────── #

    def _toggle_autostart(self):
        if self.auto_start.get():
            ok = quote_manager.enable_autostart()
            if ok:
                self._set_status("✓ Quoter will start with Windows.")
            else:
                self.auto_start.set(False)
                messagebox.showerror("Error",
                    "Could not write to registry.\n"
                    "Try running as Administrator once to enable auto-start.")
        else:
            ok = quote_manager.disable_autostart()
            if ok:
                self._set_status("Auto-start disabled.")
            else:
                self.auto_start.set(True)
                messagebox.showerror("Error", "Could not remove registry entry.")

    # ------------------------------------------------------------------ #
    #  Utilities                                                           #
    # ------------------------------------------------------------------ #

    def _save_api_key(self):
        key = self.key_entry.get().strip()
        if not key or key == getattr(self.key_entry, "_hint", ""):
            messagebox.showwarning("Empty", "Please paste your API key first.")
            return
        # Don't save the masked display value
        if "…" in key:
            self._set_status("Key already saved.")
            return
        ai_engine.save_api_key(key)
        # Mask it in the box
        self.key_entry.delete(0, "end")
        self.key_entry.config(fg="#555555")
        masked = key[:8] + "…" + key[-4:]
        self.key_entry.insert(0, masked)
        self.key_entry._hint = masked
        self._set_status("✓ API key saved to api_key.txt")

    def _set_status(self, msg: str):
        self.status.config(text=msg)

    def _on_close(self):
        self._cancel_rotation()
        self.wallpaper.destroy()
        self.root.destroy()
