"""
NaturalReader main application window.
Handles UI layout, text rendering, playback orchestration, and navigation.
"""
import os
import time
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import pygame

from constants import (
    C, DEFAULT_FONT, DEFAULT_FONT_SIZE,
    VOICES, VOICE_NAMES, VOICE_IDS,
    RATES, RATE_LABELS,
)
from extractor import load_file, tts_clean
from tts_engine import synthesize
from viewer import FileViewer


class NaturalReader(tk.Tk):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.title("NaturalReader - Free Neural TTS")
        self.geometry("1020x720")
        self.minsize(750, 500)
        self.configure(bg=C["bg"])

        # Document state
        self._paragraphs   = []
        self._para_ranges  = {}     # para index -> (text_start, text_end)
        self._current_path = ""
        self._current_idx  = 0
        self._font_size    = DEFAULT_FONT_SIZE

        # Playback state
        self._playing     = False
        self._paused      = False
        self._stop_flag   = threading.Event()
        self._play_thread = None

        pygame.mixer.init(frequency=24000, size=-16, channels=1, buffer=512)

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # =======================================================================
    # UI Construction
    # =======================================================================

    def _build_ui(self):
        self._apply_ttk_styles()
        self._build_topbar()
        self._build_body()
        self._build_statusbar()

    def _apply_ttk_styles(self):
        s = ttk.Style(self)
        s.theme_use("default")
        s.configure("TScrollbar", background=C["card"], troughcolor=C["panel"],
                    borderwidth=0, arrowcolor=C["muted"])
        s.configure("TCombobox", fieldbackground=C["card"],
                    background=C["card"], foreground=C["fg"])
        s.map("TCombobox",
              fieldbackground=[("readonly", C["card"])],
              foreground=[("readonly", C["fg"])])
        s.configure("TProgressbar", troughcolor=C["card"],
                    background=C["acc"], borderwidth=0, thickness=6)

    def _build_topbar(self):
        bar = tk.Frame(self, bg=C["panel"], pady=10)
        bar.pack(fill="x")

        self._btn(bar, "Open File", self.open_file,
                  bg=C["acc"], fg="white", bold=True).pack(side="left", padx=12)
        self._btn(bar, "View Original", self.open_viewer
                  ).pack(side="left", padx=(0, 8))

        self._divider(bar)

        self._lbl(bar, "Voice:").pack(side="left", padx=(4, 2))
        self._voice_var = tk.StringVar(value=VOICE_NAMES[0])
        ttk.Combobox(bar, textvariable=self._voice_var, values=VOICE_NAMES,
                     state="readonly", width=28).pack(side="left", padx=4)

        self._divider(bar)

        self._lbl(bar, "Speed:").pack(side="left", padx=(4, 2))
        self._rate_var = tk.StringVar(value="1x")
        rcb = ttk.Combobox(bar, textvariable=self._rate_var, values=RATE_LABELS,
                            state="readonly", width=7)
        rcb.current(3)
        rcb.pack(side="left", padx=4)

        self._divider(bar)

        self._lbl(bar, "Text size:").pack(side="left", padx=(4, 2))
        self._font_slider = tk.Scale(
            bar, from_=8, to=28, orient="horizontal",
            command=self._on_font_size_change,
            bg=C["panel"], fg=C["fg"], troughcolor=C["card"],
            highlightthickness=0, bd=0, sliderrelief="flat",
            activebackground=C["acc"], length=110, width=12,
            showvalue=True, resolution=1)
        self._font_slider.set(DEFAULT_FONT_SIZE)
        self._font_slider.pack(side="left", padx=4)

        self._file_lbl = self._lbl(bar, "No file loaded")
        self._file_lbl.pack(side="right", padx=16)

    def _build_body(self):
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=10, pady=(6, 0))
        self._build_text_pane(body)
        self._build_control_panel(body)

    def _build_text_pane(self, parent):
        wrap = tk.Frame(parent, bg=C["card"])
        wrap.pack(side="left", fill="both", expand=True)

        self._lbl(wrap, "  Click a paragraph to set start position",
                  size=8).pack(anchor="w", pady=(6, 2))

        self._text = tk.Text(
            wrap, bg=C["bg"], fg=C["fg"],
            font=(DEFAULT_FONT, DEFAULT_FONT_SIZE),
            wrap="word", cursor="arrow", relief="flat",
            insertwidth=0, padx=18, pady=10, spacing3=6)
        vsb = ttk.Scrollbar(wrap, command=self._text.yview)
        self._text.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self._text.pack(fill="both", expand=True)
        self._text.bind("<Button-1>", self._on_para_click)

        self._text.tag_configure("normal", foreground=C["fg"],  background=C["bg"])
        self._text.tag_configure("active", foreground="white",  background=C["active"])
        self._text.tag_configure("marked", foreground="white",  background=C["mark"])
        self._text.tag_configure("num",    foreground=C["num"], font=(DEFAULT_FONT, 8))

    def _build_control_panel(self, parent):
        panel = tk.Frame(parent, bg=C["panel"], width=210, padx=14, pady=14)
        panel.pack(side="right", fill="y", padx=(8, 0))
        panel.pack_propagate(False)

        # Progress
        self._section(panel, "PROGRESS")
        self._prog_var = tk.DoubleVar(value=0)
        ttk.Progressbar(panel, variable=self._prog_var, maximum=100).pack(fill="x")
        self._prog_lbl = tk.Label(panel, text="--", bg=C["panel"], fg=C["fg"],
                                  font=(DEFAULT_FONT, 9))
        self._prog_lbl.pack(pady=(4, 0))

        # Playback
        self._section(panel, "PLAYBACK")
        self._play_btn = self._btn(panel, "Play All", self.play_all,
                                   bg=C["acc"], fg="white", bold=True, width=20)
        self._play_btn.pack(fill="x", pady=2)
        self._btn(panel, "Play From Here", self.play_from_here,
                  width=20).pack(fill="x", pady=2)

        tk.Frame(panel, bg=C["muted"], height=1).pack(fill="x", pady=8)

        self._pause_btn = self._btn(panel, "Pause", self.toggle_pause, width=20)
        self._pause_btn.config(state="disabled")
        self._pause_btn.pack(fill="x", pady=2)
        self._btn(panel, "Stop", self.stop,
                  bg=C["danger"], fg="white", width=20).pack(fill="x", pady=2)

        # Navigation
        self._section(panel, "NAVIGATION")
        self._btn(panel, "< Prev Paragraph", self.prev_para,
                  width=20).pack(fill="x", pady=2)
        self._btn(panel, "> Next Paragraph", self.next_para,
                  width=20).pack(fill="x", pady=2)

        # Jump
        self._section(panel, "JUMP TO PARAGRAPH")
        jf = tk.Frame(panel, bg=C["panel"])
        jf.pack(fill="x", pady=2)
        self._jump_entry = tk.Entry(
            jf, width=7, bg=C["card"], fg=C["fg"],
            insertbackground=C["fg"], relief="flat", font=(DEFAULT_FONT, 10))
        self._jump_entry.pack(side="left", ipady=4, padx=(0, 4))
        self._jump_entry.insert(0, "1")
        self._jump_entry.bind("<Return>", lambda _: self.jump_to())
        self._btn(jf, "Go", self.jump_to, bg=C["acc"], fg="white").pack(side="left")
        tk.Label(panel, text="Enter paragraph number",
                 bg=C["panel"], fg=C["muted"], font=(DEFAULT_FONT, 8)).pack(anchor="w")

    def _build_statusbar(self):
        self._status_lbl = tk.Label(
            self, text="Open a file to begin -- MD, PDF, DOCX, TXT supported",
            bg=C["bar"], fg=C["muted"],
            font=(DEFAULT_FONT, 9), anchor="w", padx=12, pady=5)
        self._status_lbl.pack(fill="x", side="bottom")

    # -----------------------------------------------------------------------
    # UI helpers
    # -----------------------------------------------------------------------

    def _btn(self, parent, text, cmd, bg=None, fg=None, bold=False, **kw):
        return tk.Button(
            parent, text=text, command=cmd,
            bg=bg or C["btn"], fg=fg or C["fg"],
            relief="flat", cursor="hand2",
            activebackground=C["acc2"], activeforeground="white",
            font=(DEFAULT_FONT, 10, "bold" if bold else "normal"),
            padx=10, pady=7, **kw)

    def _lbl(self, parent, text, size=9, fg=None, **kw):
        return tk.Label(parent, text=text, bg=parent["bg"],
                        fg=fg or C["muted"], font=(DEFAULT_FONT, size), **kw)

    def _divider(self, parent):
        tk.Frame(parent, bg=C["muted"], width=1, height=24).pack(
            side="left", padx=8, pady=4)

    def _section(self, parent, label: str):
        tk.Label(parent, text=label, bg=C["panel"], fg=C["acc"],
                 font=(DEFAULT_FONT, 8, "bold")).pack(anchor="w", pady=(10, 3))
        tk.Frame(parent, bg=C["acc2"], height=1).pack(fill="x", pady=(0, 6))

    def _set_status(self, msg: str):
        self._status_lbl.config(text=msg)

    # =======================================================================
    # File Operations
    # =======================================================================

    def open_file(self):
        path = filedialog.askopenfilename(
            title="Select file",
            filetypes=[
                ("All supported", "*.md *.pdf *.docx *.txt"),
                ("Markdown",      "*.md"),
                ("PDF",           "*.pdf"),
                ("Word DOCX",     "*.docx"),
                ("Text",          "*.txt"),
                ("All files",     "*.*"),
            ])
        if not path:
            return
        self.stop()
        self._set_status(f"Loading {os.path.basename(path)}...")
        self.update()
        try:
            paras = load_file(path)
            if not paras:
                messagebox.showerror("NaturalReader", "No readable text found.")
                return
            self._paragraphs   = paras
            self._para_ranges  = {}
            self._current_idx  = 0
            self._current_path = path
            self._file_lbl.config(text=os.path.basename(path))
            self._render_text()
            self._set_status(
                f"Loaded {len(paras)} paragraphs. "
                "Click a paragraph to set start, then press Play.")
        except Exception as ex:
            messagebox.showerror("NaturalReader", f"Failed to read file:\n{ex}")
            self._set_status("Error loading file.")

    def open_viewer(self):
        if not self._current_path:
            messagebox.showinfo("NaturalReader", "Open a file first.")
            return
        FileViewer(self, self._current_path)

    # =======================================================================
    # Text Rendering
    # =======================================================================

    def _render_text(self):
        self._text.config(state="normal")
        self._text.delete("1.0", "end")
        self._para_ranges = {}
        for i, para in enumerate(self._paragraphs):
            start = self._text.index("end-1c")
            self._text.insert("end", f" {i+1} ", "num")
            self._text.insert("end", para + "\n\n", "normal")
            end = self._text.index("end-1c")
            self._para_ranges[i] = (start, end)
        self._text.config(state="disabled")
        self._highlight(marked=self._current_idx)

    def _highlight(self, active=None, marked=None):
        self._text.config(state="normal")
        self._text.tag_remove("active", "1.0", "end")
        self._text.tag_remove("marked", "1.0", "end")
        if active is not None and active in self._para_ranges:
            s, e = self._para_ranges[active]
            self._text.tag_add("active", s, e)
            self._text.see(s)
        if marked is not None and marked in self._para_ranges and marked != active:
            s, e = self._para_ranges[marked]
            self._text.tag_add("marked", s, e)
        self._text.config(state="disabled")

    def _on_para_click(self, event):
        if not self._paragraphs or self._playing:
            return
        pos = self._text.index(f"@{event.x},{event.y}")
        for i, (s, e) in self._para_ranges.items():
            if (self._text.compare(pos, ">=", s) and
                    self._text.compare(pos, "<", e)):
                self._current_idx = i
                self._highlight(marked=i)
                self._jump_entry.delete(0, "end")
                self._jump_entry.insert(0, str(i + 1))
                self._set_status(
                    f"Start set to paragraph {i+1}. "
                    "Press 'Play From Here' or 'Play All'.")
                break

    def _on_font_size_change(self, val):
        self._font_size = int(val)
        self._text.configure(font=(DEFAULT_FONT, self._font_size))
        self._text.tag_configure(
            "num", font=(DEFAULT_FONT, max(7, self._font_size - 3)))

    # =======================================================================
    # Playback
    # =======================================================================

    def play_all(self):
        if not self._paragraphs:
            messagebox.showinfo("NaturalReader", "Open a file first.")
            return
        self._current_idx = 0
        self._start_playback()

    def play_from_here(self):
        if not self._paragraphs:
            messagebox.showinfo("NaturalReader", "Open a file first.")
            return
        self._start_playback()

    def _start_playback(self):
        if self._playing:
            self.stop()
            time.sleep(0.25)
        self._stop_flag.clear()
        self._playing = True
        self._paused  = False
        self._play_btn.config(text="Playing...", bg=C["acc2"])
        self._pause_btn.config(state="normal", text="Pause")
        self._play_thread = threading.Thread(target=self._playback_loop, daemon=True)
        self._play_thread.start()

    def _playback_loop(self):
        total = len(self._paragraphs)
        while self._current_idx < total and not self._stop_flag.is_set():
            para    = self._paragraphs[self._current_idx]
            cleaned = tts_clean(para)
            if not cleaned or len(cleaned) < 3:
                self._current_idx += 1
                continue

            self._update_playback_ui(self._current_idx, total, cleaned)

            tmp_path = tempfile.mktemp(suffix=".mp3")
            try:
                voice = VOICE_IDS.get(self._voice_var.get(), VOICES[0][1])
                rate  = (RATES[RATE_LABELS.index(self._rate_var.get())]
                         if self._rate_var.get() in RATE_LABELS else "+0%")
                synthesize(cleaned, voice, rate, tmp_path)
                if not self._stop_flag.is_set():
                    self._play_audio(tmp_path)
            except Exception as ex:
                self.after(0, lambda e=str(ex): self._set_status(f"TTS error: {e}"))
                time.sleep(1)
            finally:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

            if not self._stop_flag.is_set():
                self._current_idx += 1

        self.after(0, self._on_playback_done)

    def _update_playback_ui(self, idx: int, total: int, text: str):
        preview = text[:70].rstrip() + ("..." if len(text) > 70 else "")
        self.after(0, lambda: self._highlight(active=idx))
        self.after(0, lambda: self._prog_lbl.config(text=f"Para {idx+1} / {total}"))
        self.after(0, lambda: self._prog_var.set((idx / total) * 100))
        self.after(0, lambda: self._set_status(f"[{idx+1}/{total}] {preview}"))

    def _play_audio(self, path: str):
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        while True:
            if self._stop_flag.is_set():
                pygame.mixer.music.stop()
                break
            if not self._paused and not pygame.mixer.music.get_busy():
                break
            time.sleep(0.08)

    def _on_playback_done(self):
        self._playing = False
        self._paused  = False
        self._play_btn.config(text="Play All", bg=C["acc"])
        self._pause_btn.config(state="disabled", text="Pause")
        if not self._stop_flag.is_set():
            self._prog_var.set(100)
            self._set_status("Finished reading.")
        else:
            self._set_status("Stopped.")

    def toggle_pause(self):
        if not self._playing:
            return
        if self._paused:
            pygame.mixer.music.unpause()
            self._paused = False
            self._pause_btn.config(text="Pause")
            self._set_status("Resumed.")
        else:
            pygame.mixer.music.pause()
            self._paused = True
            self._pause_btn.config(text="Resume")
            self._set_status("Paused.")

    def stop(self):
        self._stop_flag.set()
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass
        self._playing = False
        self._paused  = False
        self._play_btn.config(text="Play All", bg=C["acc"])
        self._pause_btn.config(state="disabled", text="Pause")
        self._set_status("Stopped.")

    def prev_para(self):
        was_playing = self._playing
        self.stop()
        self._current_idx = max(0, self._current_idx - (2 if was_playing else 1))
        self._highlight(marked=self._current_idx)
        if was_playing:
            time.sleep(0.2)
            self._start_playback()

    def next_para(self):
        was_playing = self._playing
        self.stop()
        self._current_idx = min(len(self._paragraphs) - 1, self._current_idx + 1)
        self._highlight(marked=self._current_idx)
        if was_playing:
            time.sleep(0.2)
            self._start_playback()

    def jump_to(self):
        raw = self._jump_entry.get().strip()
        try:
            n = int(raw) - 1
        except ValueError:
            messagebox.showerror("NaturalReader", "Enter a valid number.")
            return
        if not 0 <= n < len(self._paragraphs):
            messagebox.showerror("NaturalReader",
                                 f"Must be 1 to {len(self._paragraphs)}.")
            return
        was_playing = self._playing
        self.stop()
        self._current_idx = n
        self._highlight(marked=n)
        self._set_status(f"Jumped to paragraph {n+1}.")
        if was_playing:
            time.sleep(0.2)
            self._start_playback()

    # =======================================================================
    # Lifecycle
    # =======================================================================

    def _on_close(self):
        self.stop()
        try:
            pygame.mixer.quit()
        except Exception:
            pass
        self.destroy()
