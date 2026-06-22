"""
control_panel.py
Control panel for Quoter — English only.
"""

import tkinter as tk
from tkinter import messagebox

import quote_manager
import ai_engine


ROTATE_INTERVAL_MS = 3_600_000   # 1 hour


class ControlPanel:

    def __init__(self, root: tk.Tk, wallpaper):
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