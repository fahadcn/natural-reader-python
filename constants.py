"""App-wide constants: colours, voices, speeds."""

VOICES = [
    ("Aria  - US Female (warm)",        "en-US-AriaNeural"),
    ("Jenny - US Female (friendly)",    "en-US-JennyNeural"),
    ("Guy   - US Male  (confident)",    "en-US-GuyNeural"),
    ("Eric  - US Male  (professional)", "en-US-EricNeural"),
    ("Sonia - UK Female",               "en-GB-SoniaNeural"),
    ("Ryan  - UK Male",                 "en-GB-RyanNeural"),
    ("Natasha - AU Female",             "en-AU-NatashaNeural"),
]
VOICE_NAMES = [v[0] for v in VOICES]
VOICE_IDS   = {v[0]: v[1] for v in VOICES}

RATES       = ["-50%", "-25%", "-10%", "+0%", "+10%", "+25%", "+50%"]
RATE_LABELS = ["0.5x", "0.75x", "0.9x", "1x", "1.1x", "1.25x", "1.5x"]

DEFAULT_FONT      = "Segoe UI"
DEFAULT_FONT_SIZE = 11

C = {
    "bg":      "#12121e",
    "panel":   "#1e1e2e",
    "card":    "#252535",
    "acc":     "#7c3aed",
    "acc2":    "#5b21b6",
    "fg":      "#e2e8f0",
    "muted":   "#64748b",
    "btn":     "#2d2d45",
    "danger":  "#7f1d1d",
    "active":  "#3b1f6e",
    "mark":    "#1a3a2a",
    "num":     "#475569",
    "bar":     "#0a0a14",
}
