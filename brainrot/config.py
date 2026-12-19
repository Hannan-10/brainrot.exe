"""Global settings for brainrot.exe."""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT_DIR / "assets" / "audio"
GUIDE_DIR = ROOT_DIR / "assets" / "guides"

WINDOW_TITLE = "brainrot.exe"
WINDOW_W, WINDOW_H = 1280, 720
FPS = 60

CAMERA_INDEX = 0
SESSION_SECONDS = 15      # how long each player gets
COUNTDOWN_SECONDS = 3     # "get ready" before the timer starts

# Scuba: if False, either hand may be on the nose (the other one farms aura).
SCUBA_STRICT_LEFT_HAND = False

# Guide clips are phone screen recordings: crop away the app chrome
# (fractions of width/height: x0, y0, x1, y1).
GUIDE_CROP = (0.0, 0.11, 0.90, 0.75)
