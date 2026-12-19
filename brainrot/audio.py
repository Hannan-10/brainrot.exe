"""Looping audio that plays while a move is being performed and pauses otherwise."""
from pathlib import Path

import pygame


class AudioPlayer:
    def __init__(self):
        self.ok = True
        try:
            pygame.mixer.init()
        except pygame.error as exc:
            print(f"[audio] mixer unavailable, running silent: {exc}")
            self.ok = False
        self.state = "stopped"  # stopped | playing | paused

    def load(self, path: Path):
        self.stop()
        if not self.ok:
            return
        try:
            pygame.mixer.music.load(str(path))
        except pygame.error as exc:
            print(f"[audio] could not load {path}: {exc}")

    def set_active(self, active: bool):
        """Play (on repeat) while active, pause while not."""
        if not self.ok:
            return
        if active:
            if self.state == "stopped":
                pygame.mixer.music.play(loops=-1)
            elif self.state == "paused":
                pygame.mixer.music.unpause()
            self.state = "playing"
        elif self.state == "playing":
            pygame.mixer.music.pause()
            self.state = "paused"

    def stop(self):
        if self.ok:
            pygame.mixer.music.stop()
        self.state = "stopped"

    def close(self):
        self.stop()
        if self.ok:
            pygame.mixer.quit()
