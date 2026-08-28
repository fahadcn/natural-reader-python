"""
FileViewer - a separate Toplevel window that shows files in their original form.

PDF  -> pages rendered at full fidelity via PyMuPDF + PIL (zoom, fit-width, page nav).
Other -> extracted text shown in a formatted scrollable text widget.
"""
import os
import tkinter as tk
from tkinter import ttk, messagebox

from constants import C, DEFAULT_FONT

try:
    import fitz                      # PyMuPDF
    from PIL import Image, ImageTk
    _RENDER_OK = True
except ImportError:
    _RENDER_OK = False


class FileViewer(tk.Toplevel):
    """Opens a file in a dedicated read-only viewer window."""

    _MIN_ZOOM = 0.3
    _MAX_ZOOM = 4.0

    def __init__(self, parent, path: str):
        super().__init__(parent)
        self.title(os.path.basename(path))
        self.geometry("840x960")
        self.minsize(480, 400)
        self.configure(bg=C["bg"])

        self._path      = path
        self._ext       = os.path.splitext(path)[1].lower()
        self._doc       = None
        self._page_idx  = 0
        self._zoom      = 1.4
        self._photo_ref = None   # prevent garbage collection

        self._build_toolbar()
        self._build_canvas_area()

        if self._ext == ".pdf" and _RENDER_OK:
            self._open_pdf()
        else:
            self._open_text_fallback()

    # =======================================================================
    # UI
    # =======================================================================

    def _build_toolbar(self):
        tb = tk.Frame(self, bg=C["panel"], pady=7)
        tb.pack(fill="x")

        def tbtn(text, cmd, **kw):
            return tk.Button(
                tb, text=text, command=cmd,
                bg=kw.pop("bg", C["btn"]), fg=kw.pop("fg", C["fg"]),
                relief="flat", cursor="hand2",
                font=(DEFAULT_FONT, 9),
                padx=8, pady=4,
                activebackground=C["acc2"], activeforeground="white",
                **kw)

        # Page navigation
        self._prev_btn = tbtn("< Prev", self._prev_page)
        self._prev_btn.pack(side="left", padx=(10, 2))

        self._page_lbl = tk.Label(tb, text="", bg=C["panel"], fg=C["fg"],
                                  font=(DEFAULT_FONT, 9), width=14)
        self._page_lbl.pack(side="left", padx=4)

        self._next_btn = tbtn("Next >", self._next_page)
        self._next_btn.pack(side="left", padx=(2, 10))

        tk.Frame(tb, bg=C["muted"], width=1, height=22).pack(
            side="left", padx=6, pady=4)

        # Zoom
        tk.Label(tb, text="Zoom:", bg=C["panel"], fg=C["muted"],
                 font=(DEFAULT_FONT, 9)).pack(side="left", padx=(8, 2))

        self._zoom_slider = tk.Scale(
            tb, from_=30, to=400, orient="horizontal",
            command=self._on_zoom_slider,
            bg=C["panel"], fg=C["fg"], troughcolor=C["card"],
            highlightthickness=0, bd=0, sliderrelief="flat",
            activebackground=C["acc"], length=130, width=10,
            showvalue=True, resolution=5)
        self._zoom_slider.set(int(self._zoom * 100))
        self._zoom_slider.pack(side="left", padx=4)

        tbtn("Fit Width", self._fit_width).pack(side="left", padx=(6, 4))

        tk.Frame(tb, bg=C["muted"], width=1, height=22).pack(
            side="left", padx=6, pady=4)

        tbtn("Zoom In  +", self._zoom_in).pack(side="left",  padx=2)
        tbtn("Zoom Out -", self._zoom_out).pack(side="left", padx=2)

    def _build_canvas_area(self):
        frame = tk.Frame(self, bg=C["bg"])
        frame.pack(fill="both", expand=True)

        self._canvas = tk.Canvas(frame, bg=C["bg"], highlightthickness=0)
        vsb = ttk.Scrollbar(frame, orient="vertical",   command=self._canvas.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self._canvas.xview)
        self._canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        vsb.pack(side="right",  fill="y")
        hsb.pack(side="bottom", fill="x")
        self._canvas.pack(fill="both", expand=True)

        self._canvas.bind("<MouseWheel>", self._on_mousewheel)
        self._canvas.bind("<Button-4>",   self._on_mousewheel)  # Linux scroll up
        self._canvas.bind("<Button-5>",   self._on_mousewheel)  # Linux scroll down

    # =======================================================================
    # PDF rendering
    # =======================================================================

    def _open_pdf(self):
        try:
            self._doc = fitz.open(self._path)
            self._render_current_page()
        except Exception as ex:
            messagebox.showerror("Viewer", f"Cannot open PDF:\n{ex}", parent=self)
            self.destroy()

    def _render_current_page(self):
        if not self._doc:
            return
        page = self._doc[self._page_idx]
        mat  = fitz.Matrix(self._zoom, self._zoom)
        pix  = page.get_pixmap(matrix=mat, alpha=False)
        img  = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        photo = ImageTk.PhotoImage(img)

        self._canvas.delete("all")
        self._canvas.config(scrollregion=(0, 0, pix.width, pix.height))
        self._canvas.create_image(0, 0, anchor="nw", image=photo)
        self._photo_ref = photo   # keep alive

        total = len(self._doc)
        self._page_lbl.config(text=f"Page {self._page_idx + 1} / {total}")
        self._prev_btn.config(state="normal" if self._page_idx > 0          else "disabled")
        self._next_btn.config(state="normal" if self._page_idx < total - 1  else "disabled")

    def _prev_page(self):
        if self._page_idx > 0:
            self._page_idx -= 1
            self._render_current_page()
            self._canvas.yview_moveto(0)

    def _next_page(self):
        if self._doc and self._page_idx < len(self._doc) - 1:
            self._page_idx += 1
            self._render_current_page()
            self._canvas.yview_moveto(0)

    def _on_zoom_slider(self, val):
        self._zoom = int(val) / 100
        if self._doc:
            self._render_current_page()

    def _zoom_in(self):
        self._set_zoom(self._zoom + 0.15)

    def _zoom_out(self):
        self._set_zoom(self._zoom - 0.15)

    def _fit_width(self):
        if not self._doc:
            return
        canvas_w = self._canvas.winfo_width()
        if canvas_w < 10:
            return
        page_w = self._doc[self._page_idx].rect.width
        self._set_zoom(canvas_w / page_w)

    def _set_zoom(self, zoom: float):
        self._zoom = max(self._MIN_ZOOM, min(self._MAX_ZOOM, zoom))
        self._zoom_slider.set(int(self._zoom * 100))
        if self._doc:
            self._render_current_page()

    # =======================================================================
    # Text fallback (DOCX, MD, TXT — or PDF when pymupdf unavailable)
    # =======================================================================

    def _open_text_fallback(self):
        self._page_lbl.config(text="Text view")
        self._prev_btn.config(state="disabled")
        self._next_btn.config(state="disabled")
        self._zoom_slider.config(state="disabled")

        if not _RENDER_OK and self._ext == ".pdf":
            msg = ("PyMuPDF / Pillow not installed.\n"
                   "Run:  pip install pymupdf Pillow\nShowing extracted text instead.")
            messagebox.showwarning("Viewer", msg, parent=self)

        try:
            from extractor import load_file
            paras = load_file(self._path)
        except Exception as ex:
            messagebox.showerror("Viewer", f"Cannot read file:\n{ex}", parent=self)
            return

        self._canvas.destroy()

        txt = tk.Text(
            self, bg="#1a1a2e", fg=C["fg"],
            font=(DEFAULT_FONT, 12), wrap="word",
            relief="flat", padx=24, pady=18, spacing3=10)
        vsb = ttk.Scrollbar(self, command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right",  fill="y")
        txt.pack(fill="both", expand=True)

        txt.tag_configure("para", spacing1=4, spacing3=4)
        for para in paras:
            txt.insert("end", para + "\n\n", "para")
        txt.config(state="disabled")

    # =======================================================================
    # Scroll / mouse
    # =======================================================================

    def _on_mousewheel(self, event):
        direction = -3 if (event.num == 4 or event.delta > 0) else 3
        self._canvas.yview_scroll(direction, "units")

    # =======================================================================
    # Cleanup
    # =======================================================================

    def destroy(self):
        if self._doc:
            try:
                self._doc.close()
            except Exception:
                pass
        super().destroy()
