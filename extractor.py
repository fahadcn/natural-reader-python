"""
Text extraction from MD, PDF, DOCX, and TXT files.
Each format is extracted into a flat list of paragraph strings.
"""
import os
import re

try:
    import pdfplumber
    _PDF_OK = True
except ImportError:
    _PDF_OK = False

try:
    import docx as _docx_mod
    _DOCX_OK = True
except ImportError:
    _DOCX_OK = False


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_file(path: str) -> list:
    """Dispatch to the correct extractor based on file extension."""
    ext = os.path.splitext(path)[1].lower()
    extractors = {
        ".pdf":  _extract_pdf,
        ".md":   _extract_md,
        ".docx": _extract_docx,
    }
    return extractors.get(ext, _extract_txt)(path)


def tts_clean(text: str) -> str:
    """Strip non-ASCII printable chars and collapse whitespace for TTS."""
    t = re.sub(r"[^\x20-\x7e\s]", " ", text)
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------------------
# Format-specific extractors
# ---------------------------------------------------------------------------

def _extract_txt(path: str) -> list:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()
    return _split_paragraphs(raw)


def _extract_md(path: str) -> list:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()
    t = raw
    t = re.sub(r"^#{1,6}\s+",             "",   t, flags=re.MULTILINE)
    t = re.sub(r"\*\*(.+?)\*\*",          r"\1", t)
    t = re.sub(r"\*(.+?)\*",              r"\1", t)
    t = re.sub(r"`{1,3}[^`\n]*`{1,3}",   "",   t)
    t = re.sub(r"```[\s\S]+?```",         "",   t)
    t = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", t)
    t = re.sub(r"^[-*+]\s+",              "",   t, flags=re.MULTILINE)
    t = re.sub(r"^\d+\.\s+",             "",   t, flags=re.MULTILINE)
    t = re.sub(r"^>\s*",                  "",   t, flags=re.MULTILINE)
    t = re.sub(r"---+",                   "",   t)
    t = re.sub(r"\|[^\n]+\|",            "",   t)
    return _split_paragraphs(t)


def _extract_pdf(path: str) -> list:
    if not _PDF_OK:
        raise ImportError("pdfplumber not installed")
    paras = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            for chunk in re.split(r"\n{2,}|\n(?=[A-Z])", text):
                c = chunk.strip()
                if c and len(c) > 8:
                    paras.append(c)
    return paras


def _extract_docx(path: str) -> list:
    if not _DOCX_OK:
        raise ImportError("python-docx not installed")
    doc = _docx_mod.Document(path)
    return [
        p.text.strip() for p in doc.paragraphs
        if p.text.strip() and len(p.text.strip()) > 4
    ]


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------

def _split_paragraphs(text: str) -> list:
    return [
        p.strip() for p in re.split(r"\n{2,}", text)
        if p.strip() and len(p.strip()) > 4
    ]
