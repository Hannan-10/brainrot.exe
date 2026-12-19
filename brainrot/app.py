"""Main loop: menu -> camera (countdown, 15 s round) -> results."""
import time

import cv2
import pygame

from brainrot import config as C
from brainrot.audio import AudioPlayer
from brainrot.moves import ALL_MOVES
from brainrot.ui import draw
from brainrot.ui.screens import Renderer
from brainrot.ui.video import VideoLoop

AGAIN_KEYS = (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN)


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(C.WINDOW_TITLE)
        self.screen = pygame.display.set_mode((C.WINDOW_W, C.WINDOW_H), pygame.SCALED | pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.moves = [cls() for cls in ALL_MOVES]
        self.ui = Renderer(self.moves)
        self.guides = [VideoLoop(m.guide_path, m.guide_start) for m in self.moves]
        self.guides = [g if g.ok else None for g in self.guides]
        self.audio = AudioPlayer()
        self.tracker = None
        self.cap = None

        self.state = "menu"
        self.state_t = time.time()
        self.move_i = 0
        self.hover = -1
        self.frozen = None
        self.error = ("", "")
        self.running = True

    # ------------------------------------------------------------ helpers
    @property
    def move(self):
        return self.moves[self.move_i]

    def goto(self, state):
        self.state, self.state_t = state, time.time()

    def _open_camera(self):
        cap = cv2.VideoCapture(C.CAMERA_INDEX, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(C.CAMERA_INDEX)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        return cap

    def _close_camera(self):
        self.audio.stop()
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def start_round(self):
        self.move.reset()
        self.audio.stop()
        self.last_t = time.time()
        self.goto("countdown")

    def to_menu(self):
        self._close_camera()
        self.goto("menu")

    # ------------------------------------------------------------ events
    def handle(self, ev):
        if ev.type == pygame.QUIT:
            self.running = False
            return
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_f, pygame.K_F11):
            pygame.display.toggle_fullscreen()
            return

        if self.state == "menu":
            if ev.type == pygame.MOUSEMOTION:
                self.hover = next((i for i, r in enumerate(self.ui.card_rects()) if r.collidepoint(ev.pos)), -1)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.hover >= 0:
                self.select(self.hover)
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                    self.running = False
                for i, m in enumerate(self.moves):
                    if ev.unicode == m.key:
                        self.select(i)

        elif self.state in ("countdown", "play"):
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                self.to_menu()

        elif self.state == "results":
            if time.time() - self.state_t < 0.4:   # don't skip results by accident
                return
            again, menu = self.ui.result_buttons()
            if ev.type == pygame.MOUSEMOTION:
                self.hover = 0 if again.collidepoint(ev.pos) else 1 if menu.collidepoint(ev.pos) else -1
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if again.collidepoint(ev.pos):
                    self.start_round()
                elif menu.collidepoint(ev.pos):
                    self.to_menu()
            elif ev.type == pygame.KEYDOWN:
                if ev.key in AGAIN_KEYS:
                    self.start_round()
                elif ev.key in (pygame.K_m, pygame.K_ESCAPE):
                    self.to_menu()
                elif ev.key == pygame.K_q:
                    self.running = False

        elif self.state == "error":
            if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                self.to_menu()

    def select(self, i):
        self.move_i = i
        self.hover = -1
        self.goto("loading")

    # ------------------------------------------------------------ frame
    def frame(self):
        now = time.time()
        st = now - self.state_t

        if self.state == "menu":
            self.ui.menu(self.screen, self.guides, self.hover, now, st)

        elif self.state == "loading":
            self.ui.loading(self.screen, now)
            if st > 0.15:   # let the loading screen paint before blocking
                pygame.display.flip()
                if self.tracker is None:
                    from brainrot.pose_tracker import PoseTracker
                    self.tracker = PoseTracker()
                self.cap = self._open_camera()
                if not self.cap.isOpened():
                    self._close_camera()
                    self.error = ("No camera found", "Plug in / allow your webcam and try again.")
                    self.goto("error")
                else:
                    self.audio.load(self.move.audio_path)
                    self.start_round()

        elif self.state in ("countdown", "play"):
            self.game_frame(now, st)

        elif self.state == "results":
            self.ui.results(self.screen, self.frozen, self.move, self.hover, st)

        elif self.state == "error":
            self.ui.message(self.screen, now, *self.error)

    def game_frame(self, now, st):
        ok, raw = self.cap.read()
        if not ok:
            self._close_camera()
            self.error = ("Camera error", "Lost the webcam feed.")
            self.goto("error")
            return
        dt, self.last_t = now - self.last_t, now
        body = self.tracker.process(raw)
        cam, scale, offset = draw.cover(raw, (C.WINDOW_W, C.WINDOW_H))
        guide = self.guides[self.move_i]
        move = self.move

        if self.state == "countdown":
            move.update(body, now, dt, scoring=False)
            self.ui.camera(self.screen, cam)
            self.ui.skeleton(self.screen, body, scale, offset, move.color)
            self.ui.hud(self.screen, move, guide, "countdown", C.SESSION_SECONDS, now, False)
            self.ui.countdown(self.screen, move, st)
            if st >= C.COUNTDOWN_SECONDS:
                move.reset()
                self.goto("play")
            return

        remaining = max(0.0, C.SESSION_SECONDS - st)
        move.update(body, now, dt, scoring=True)
        active = move.is_active(now)
        self.audio.set_active(active)
        self.ui.camera(self.screen, cam)
        self.ui.skeleton(self.screen, body, scale, offset, (60, 232, 140) if active else move.color)
        self.ui.hud(self.screen, move, guide, "play", remaining, now, self.audio.state == "playing")

        if remaining <= 0:
            self.audio.stop()
            frozen = draw.blur(cam, 10)
            shade = pygame.Surface(frozen.get_size(), pygame.SRCALPHA)
            shade.fill((6, 6, 12, 150))
            frozen.blit(shade, (0, 0))
            self.frozen = frozen
            self.hover = -1
            self.goto("results")

    # ------------------------------------------------------------ run
    def run(self):
        try:
            while self.running:
                for ev in pygame.event.get():
                    self.handle(ev)
                if not self.running:
                    break
                self.frame()
                pygame.display.flip()
                self.clock.tick(C.FPS)
        finally:
            self._close_camera()
            self.audio.close()
            for g in self.guides:
                if g:
                    g.close()
            if self.tracker:
                self.tracker.close()
            pygame.quit()
