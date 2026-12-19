"""All screens: menu, loading, in-game HUD, countdown, results, errors."""
import math

import numpy as np
import pygame

from brainrot import config as C
from brainrot.pose_tracker import LM, SKELETON
from brainrot.ui import draw
from brainrot.ui import theme as T

W, H = C.WINDOW_W, C.WINDOW_H


def _ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


class Renderer:
    def __init__(self, moves):
        self.f = T.Fonts()
        self.moves = moves
        self.bg = draw.vertical_gradient((W, H), T.BG_TOP, T.BG_BOTTOM).convert()
        self.blobs = [draw.radial_blob(380, m.color, 70) for m in moves]
        self.top_fade = draw.vertical_fade((W, 190), (0, 0, 0), 190, top_dark=True)
        self.bottom_fade = draw.vertical_fade((W, 230), (0, 0, 0), 210, top_dark=False)
        self.edge_green = draw.edge_glow((W, H), T.GREEN, 120, 150)
        self.title = draw.gradient_text(self.f("black", 92), "brainrot.exe", (255, 150, 60), (255, 70, 180))
        self.title_glow = draw.glow(self.title, (255, 90, 150), 6, 30)
        self.card_mask_cache = {}

    # ------------------------------------------------------------ shared
    def background(self, surf, now):
        surf.blit(self.bg, (0, 0))
        anchors = [(0.18, 0.35), (0.55, 0.85), (0.88, 0.3)]
        for i, (blob, (ax, ay)) in enumerate(zip(self.blobs, anchors)):
            x = ax * W + math.sin(now * 0.35 + i * 2.1) * 70
            y = ay * H + math.cos(now * 0.28 + i * 1.3) * 50
            surf.blit(blob, (x - blob.get_width() / 2, y - blob.get_height() / 2))

    def _keycap(self, surf, label, center, color, size=34):
        r = pygame.Rect(0, 0, size, size)
        r.center = center
        draw.rrect(surf, (*color, 40), r, 9)
        draw.rrect(surf, (*color, 160), r, 9, 2)
        draw.text(surf, self.f("bold", int(size * 0.55)), label, color, r.center, "center")

    def _button(self, surf, rect, label, key, primary, color, hover):
        rect = pygame.Rect(rect)
        if primary:
            fill = tuple(min(255, int(c * (1.12 if hover else 1))) for c in color)
            draw.rrect(surf, (*fill, 255), rect, rect.h // 2)
            fg = (20, 14, 26)
        else:
            draw.glass(surf, rect, rect.h // 2, (255, 255, 255, 34 if hover else 18), (255, 255, 255, 60))
            fg = T.TEXT
        f = self.f("bold", 22)
        k = self.f("semi", 15)
        lab = f.render(label, True, fg)
        key_img = k.render(key, True, fg)
        key_img.set_alpha(150)
        total = lab.get_width() + 12 + key_img.get_width()
        x = rect.centerx - total // 2
        surf.blit(lab, (x, rect.centery - lab.get_height() // 2))
        surf.blit(key_img, (x + lab.get_width() + 12, rect.centery - key_img.get_height() // 2 + 1))

    # ------------------------------------------------------------ menu
    def card_rects(self):
        cw, ch, gap = 356, 432, 34
        x0 = (W - (3 * cw + 2 * gap)) // 2
        return [pygame.Rect(x0 + i * (cw + gap), 214, cw, ch) for i in range(3)]

    def menu(self, surf, guides, hover, now, intro):
        self.background(surf, now)

        # header
        label = draw.spaced(self.f("semi", 15), "SELECT YOUR BRAINROT", T.MUTED, 5)
        surf.blit(label, label.get_rect(center=(W // 2, 52)))
        tr = self.title.get_rect(center=(W // 2, 118))
        g = self.title_glow
        g.set_alpha(120 + int(50 * math.sin(now * 2)))
        surf.blit(g, g.get_rect(center=tr.center))
        surf.blit(self.title, tr)

        for i, (move, rect) in enumerate(zip(self.moves, self.card_rects())):
            appear = _ease_out((intro - i * 0.08) / 0.5)
            hov = hover == i
            r = rect.move(0, int((1 - appear) * 40) - (8 if hov else 0))
            if hov:
                halo = draw.radial_blob(300, move.color, 90)
                surf.blit(halo, halo.get_rect(center=r.center))
            draw.glass(surf, r, 26, (255, 255, 255, 26 if hov else 14),
                       (*move.color, 210) if hov else T.GLASS_BORDER, 2 if hov else 1)

            # video preview
            vr = pygame.Rect(r.x + 14, r.y + 14, r.w - 28, 272)
            vid = guides[i].surface(now, vr.size, 18) if guides[i] else None
            if vid:
                surf.blit(vid, vr)
            else:
                draw.rrect(surf, (*move.color, 40), vr, 18)
            # accent strip under the video
            pygame.draw.rect(surf, move.color, (vr.x + 18, vr.bottom + 16, 36, 4), border_radius=2)

            self._keycap(surf, move.key, (r.right - 40, vr.bottom + 46), move.color)
            draw.text(surf, self.f("black", 36), move.title, T.TEXT, (vr.x + 16, vr.bottom + 26))
            draw.text(surf, self.f("regular", 18), move.tagline, T.MUTED, (vr.x + 18, vr.bottom + 80))
            if hov:
                draw.text(surf, self.f("semi", 15), "CLICK TO PLAY  ->", move.color,
                          (vr.x + 18, r.bottom - 34))

        hint = (f"Press 1 / 2 / 3 or click a card   ·   {C.SESSION_SECONDS} seconds per player"
                "   ·   F fullscreen   ·   Esc quit")
        draw.text(surf, self.f("regular", 16), hint, T.DIM, (W // 2, H - 34), "center")

    # ------------------------------------------------------------ loading / errors
    def loading(self, surf, now, msg="Opening camera"):
        self.background(surf, now)
        c = (W // 2, H // 2 - 20)
        a = now * 1.4
        for k in range(12):   # orbiting dots, growing toward the head
            ang = 2 * math.pi * (a + k / 12)
            col = self.moves[k % len(self.moves)].color
            pygame.draw.circle(surf, col, (c[0] + math.cos(ang) * 40, c[1] + math.sin(ang) * 40),
                               1.5 + k * 0.45)
        draw.text(surf, self.f("semi", 24), msg + "." * (int(now * 3) % 4), T.TEXT,
                  (W // 2, H // 2 + 60), "center")

    def message(self, surf, now, title, body, color=T.RED):
        self.background(surf, now)
        card = pygame.Rect(0, 0, 620, 260)
        card.center = (W // 2, H // 2)
        draw.glass(surf, card, 28, (255, 255, 255, 18))
        draw.text(surf, self.f("black", 40), title, color, (card.centerx, card.y + 70), "center")
        draw.text(surf, self.f("regular", 20), body, T.MUTED, (card.centerx, card.y + 130), "center")
        draw.text(surf, self.f("semi", 17), "Press any key to go back", T.DIM,
                  (card.centerx, card.bottom - 46), "center")

    # ------------------------------------------------------------ game
    def camera(self, surf, cam_surf):
        surf.blit(cam_surf, (0, 0))
        surf.blit(self.top_fade, (0, 0))
        surf.blit(self.bottom_fade, (0, H - self.bottom_fade.get_height()))

    def skeleton(self, surf, body, scale, offset, color):
        if body is None:
            return
        pts = [tuple(map(float, p)) for p in body.pts * scale - np.array(offset, dtype=np.float32)]
        layer = pygame.Surface((W, H), pygame.SRCALPHA)
        for a, b in SKELETON:
            if body.visible(a, 0.3) and body.visible(b, 0.3):
                pa, pb = pts[LM[a]], pts[LM[b]]
                pygame.draw.line(layer, (*color, 60), pa, pb, 16)
                pygame.draw.line(layer, (*color, 230), pa, pb, 6)
        for name in ("left_wrist", "right_wrist", "left_elbow", "right_elbow",
                     "left_shoulder", "right_shoulder", "nose"):
            if body.visible(name, 0.3):
                p = pts[LM[name]]
                pygame.draw.circle(layer, (*color, 80), p, 15)
                pygame.draw.circle(layer, (255, 255, 255, 255), p, 7)
        surf.blit(layer, (0, 0))

    def hud(self, surf, move, guide, phase, remaining, now, audio_on):
        active = move.is_active(now) and phase == "play"

        if active:
            self.edge_green.set_alpha(150 + int(70 * math.sin(now * 8)))
            surf.blit(self.edge_green, (0, 0))

        # move pill (top-left)
        f = self.f("bold", 22)
        title = f.render(move.title, True, T.TEXT)
        pill = pygame.Rect(28, 28, title.get_width() + 62 + (44 if audio_on else 0), 50)
        draw.glass(surf, pill, 25, (10, 10, 18, 150), (255, 255, 255, 40))
        pygame.draw.circle(surf, move.color, (pill.x + 26, pill.centery), 7)
        surf.blit(title, (pill.x + 44, pill.centery - title.get_height() // 2))
        if audio_on:  # tiny equalizer
            bx = pill.right - 40
            for k in range(4):
                h = 6 + abs(math.sin(now * 9 + k * 1.7)) * 16
                pygame.draw.rect(surf, T.GREEN, (bx + k * 7, pill.centery + 11 - h, 4, h), border_radius=2)

        # score (top-centre) with bounce on each rep
        bounce = 1 + 0.35 * max(0.0, 1 - (now - move.pop_time) / 0.25)
        num = self.f("black", 76).render(move.score_text(), True, T.TEXT)
        if bounce > 1.001:
            num = pygame.transform.smoothscale(
                num, (int(num.get_width() * bounce), int(num.get_height() * bounce)))
        surf.blit(num, num.get_rect(center=(W // 2, 66)))
        lab = draw.spaced(self.f("semi", 15), move.score_label, move.color, 4)
        surf.blit(lab, lab.get_rect(center=(W // 2, 122)))

        # timer ring (top-right)
        frac = remaining / C.SESSION_SECONDS
        urgent = phase == "play" and remaining < 4
        col = T.RED if urgent else move.color
        center = (W - 78, 78)
        pygame.draw.circle(surf, (10, 10, 18), center, 50)
        draw.ring(surf, center, 50, 8, frac, col, (255, 255, 255, 40))
        secs = f"{math.ceil(remaining)}" if phase == "play" else str(C.SESSION_SECONDS)
        draw.text(surf, self.f("black", 34), secs, T.RED if urgent else T.TEXT, (center[0], center[1] - 6), "center")
        draw.text(surf, self.f("semi", 12), "SEC", T.MUTED, (center[0], center[1] + 22), "center")

        # guide clip (bottom-right)
        gr = pygame.Rect(W - 28 - 190, H - 28 - 268, 190, 268)
        draw.glass(surf, gr.inflate(12, 40).move(0, -14), 22, (10, 10, 18, 160), (255, 255, 255, 40))
        draw.text(surf, self.f("bold", 13), "DO THIS", move.color, (gr.x + 4, gr.y - 30))
        vid = guide.surface(now, gr.size, 16) if guide else None
        if vid:
            surf.blit(vid, gr)

        # instructions (bottom-left)
        y = H - 40 - 30 * len(move.instructions)
        for i, line in enumerate(move.instructions):
            c = (44, y + i * 30 + 11)
            pygame.draw.circle(surf, (*move.color,), c, 11)
            draw.text(surf, self.f("bold", 13), str(i + 1), (20, 14, 26), c, "center")
            draw.text(surf, self.f("regular", 18), line, T.TEXT, (64, y + i * 30), alpha=220)

        # hint pill (bottom-centre)
        hf = self.f("bold", 26)
        hint = hf.render(move.hint, True, (16, 24, 18) if active else T.TEXT)
        hp = pygame.Rect(0, 0, hint.get_width() + 64, 60)
        hp.midbottom = (W // 2 - 60, H - 150)
        if active:
            draw.rrect(surf, (*T.GREEN, 240), hp, 30)
        else:
            draw.glass(surf, hp, 30, (10, 10, 18, 170), (255, 255, 255, 50))
        surf.blit(hint, hint.get_rect(center=hp.center))

        # pop text
        age = now - move.pop_time
        if move.pop_text and age < 0.7 and phase == "play":
            t = age / 0.7
            img = self.f("black", 120).render(move.pop_text, True, move.color)
            s = 0.7 + _ease_out(t / 0.4) * 0.5
            img = pygame.transform.smoothscale(img, (int(img.get_width() * s), int(img.get_height() * s)))
            img.set_alpha(int(255 * (1 - t ** 2)))
            surf.blit(img, img.get_rect(center=(W // 2 - 60, H // 2 - 40 - t * 60)))

    def countdown(self, surf, move, elapsed):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((6, 6, 12, 150))
        surf.blit(shade, (0, 0))
        n = max(1, C.COUNTDOWN_SECONDS - int(elapsed))
        t = elapsed % 1.0
        label = draw.spaced(self.f("semi", 20), "GET READY", T.MUTED, 8)
        surf.blit(label, label.get_rect(center=(W // 2 - 60, H // 2 - 150)))
        img = self.f("black", 220).render(str(n), True, T.TEXT)
        s = 1.5 - 0.5 * _ease_out(t / 0.35)
        img = pygame.transform.smoothscale(img, (int(img.get_width() * s), int(img.get_height() * s)))
        img.set_alpha(int(255 * (1 - max(0, t - 0.7) / 0.3)))
        g = draw.glow(img, move.color, 6, 30)
        surf.blit(g, g.get_rect(center=(W // 2 - 60, H // 2 - 20)))
        surf.blit(img, img.get_rect(center=(W // 2 - 60, H // 2 - 20)))

    # ------------------------------------------------------------ results
    def result_buttons(self):
        card = self._result_card()
        bw, bh = 230, 58
        y = card.bottom - 92
        again = pygame.Rect(card.centerx - bw - 10, y, bw, bh)
        menu = pygame.Rect(card.centerx + 10, y, bw, bh)
        return again, menu

    def _result_card(self):
        card = pygame.Rect(0, 0, 640, 500)
        card.center = (W // 2, H // 2)
        return card

    def results(self, surf, frozen, move, hover_btn, t):
        surf.blit(frozen, (0, 0))
        card = self._result_card()
        appear = _ease_out(t / 0.45)
        card = card.move(0, int((1 - appear) * 50))
        halo = draw.radial_blob(420, move.color, 70)
        surf.blit(halo, halo.get_rect(center=card.center))
        draw.glass(surf, card, 32, (16, 14, 26, 220), (*move.color, 140), 2)

        lab = draw.spaced(self.f("semi", 16), "TIME'S UP", T.MUTED, 7)
        surf.blit(lab, lab.get_rect(center=(card.centerx, card.y + 52)))
        draw.text(surf, self.f("black", 30), move.title, move.color, (card.centerx, card.y + 94), "center")

        # count-up score
        shown = int(move.score * _ease_out(t / 0.9))
        num = draw.gradient_text(self.f("black", 140), str(shown), (255, 255, 255), move.color)
        surf.blit(num, num.get_rect(center=(card.centerx, card.y + 200)))
        sl = draw.spaced(self.f("semi", 16), move.score_label, T.MUTED, 5)
        surf.blit(sl, sl.get_rect(center=(card.centerx, card.y + 272)))

        rank = move.rank()
        rf = self.f("bold", 24)
        rimg = rf.render(rank, True, T.GOLD)
        rp = pygame.Rect(0, 0, rimg.get_width() + 48, 46)
        rp.center = (card.centerx, card.y + 326)
        draw.rrect(surf, (*T.GOLD, 34), rp, 23)
        draw.rrect(surf, (*T.GOLD, 120), rp, 23, 1)
        surf.blit(rimg, rimg.get_rect(center=rp.center))

        again, menu = self.result_buttons()
        dy = int((1 - appear) * 50)
        self._button(surf, again.move(0, dy), "Next player", "R", True, move.color, hover_btn == 0)
        self._button(surf, menu.move(0, dy), "Menu", "M", False, move.color, hover_btn == 1)
