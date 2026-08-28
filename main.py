#!/usr/bin/env python3
"""
NaturalReader - entry point.
Auto-installs all required packages, then launches the app.

Run:  python "E:\natural_reader\main.py"
"""
import sys
import subprocess


REQUIRED = [
    ("edge-tts",    "edge_tts"),
    ("pygame",      "pygame"),
    ("pdfplumber",  "pdfplumber"),
    ("pymupdf",     "fitz"),
    ("Pillow",      "PIL"),
]
OPTIONAL = [
    ("python-docx", "docx"),
]


def ensure_packages():
    for pkg, mod in REQUIRED:
        try:
            __import__(mod)
        except ImportError:
            print(f"Installing {pkg}...")
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", pkg, "-q"])
    for pkg, mod in OPTIONAL:
        try:
            __import__(mod)
        except ImportError:
            try:
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", pkg, "-q"])
            except Exception:
                print(f"Warning: optional package {pkg} could not be installed.")


if __name__ == "__main__":
    ensure_packages()
    from app import NaturalReader
    NaturalReader().mainloop()
