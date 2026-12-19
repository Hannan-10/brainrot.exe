"""Colors and fonts."""
import os

import pygame

BG_TOP = (14, 10, 28)
BG_BOTTOM = (6, 6, 12)
TEXT = (246, 246, 250)
MUTED = (160, 160, 182)
DIM = (105, 105, 128)
GREEN = (60, 232, 140)
RED = (255, 70, 90)
GOLD = (255, 214, 90)
GLASS = (255, 255, 255, 16)
GLASS_BORDER = (255, 255, 255, 34)

_WIN_FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
_FONT_FILES = {
    "black": ["seguibl.ttf", "ariblk.ttf"],
    "bold": ["segoeuib.ttf", "arialbd.ttf"],
    "semi": ["seguisb.ttf", "segoeuib.ttf"],
    "regular": ["segoeui.ttf", "arial.ttf"],
}
_FALLBACK = {
    "black": ("segoeuiblack,arialblack,helveticaneue,dejavusans", True),
    "bold": ("segoeui,helveticaneue,arial,dejavusans", True),
    "semi": ("segoeui,helveticaneue,arial,dejavusans", True),
    "regular": ("segoeui,helveticaneue,arial,dejavusans", False),
}


class Fonts:
    def __init__(self):
        self._paths = {}
        self._cache = {}
        for kind, files in _FONT_FILES.items():
            path = next((os.path.join(_WIN_FONTS, f) for f in files
                         if os.path.exists(os.path.join(_WIN_FONTS, f))), None)
            if path is None:
                names, bold = _FALLBACK[kind]
                path = pygame.font.match_font(names, bold=bold)
            self._paths[kind] = path

    def __call__(self, kind, size):
        key = (kind, size)
        if key not in self._cache:
            self._cache[key] = pygame.font.Font(self._paths[kind], size)
        return self._cache[key]
