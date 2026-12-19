"""Low-level pygame drawing helpers."""
import math

import cv2
import numpy as np
import pygame
from pygame import gfxdraw

from brainrot.ui import theme as T


def rrect(surf, color, rect, radius, width=0):
    """Rounded rect that respects alpha."""
    rect = pygame.Rect(rect)
    if len(color) == 4 and color[3] < 255:
        tmp = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(tmp, color, tmp.get_rect(), width, border_radius=radius)
        surf.blit(tmp, rect.topleft)
    else:
        pygame.draw.rect(surf, color, rect, width, border_radius=radius)


def glass(surf, rect, radius=22, fill=T.GLASS, border=T.GLASS_BORDER, border_w=1):
    rrect(surf, fill, rect, radius)
    if border:
        rrect(surf, border, rect, radius, border_w)


def text(surf, font, s, color, pos, anchor="topleft", alpha=255):
    img = font.render(s, True, color)
    if alpha < 255:
        img.set_alpha(alpha)
    r = img.get_rect(**{anchor: pos})
    surf.blit(img, r)
    return r


def spaced(font, s, color, spacing=3):
    """Letter-spaced text surface."""
    glyphs = [font.render(c, True, color) for c in s]
    w = sum(g.get_width() for g in glyphs) + spacing * (len(glyphs) - 1)
    out = pygame.Surface((max(w, 1), font.get_height()), pygame.SRCALPHA)
    x = 0
    for g in glyphs:
        out.blit(g, (x, 0))
        x += g.get_width() + spacing
    return out


def gradient_text(font, s, c1, c2):
    img = font.render(s, True, (255, 255, 255)).convert_alpha()
    w, h = img.get_size()
    grad = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        t = x / max(w - 1, 1)
        col = [int(a + (b - a) * t) for a, b in zip(c1, c2)]
        pygame.draw.line(grad, (*col, 255), (x, 0), (x, h))
    img.blit(grad, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return img


def blur(surf, factor=8):
    w, h = surf.get_size()
    small = pygame.transform.smoothscale(surf, (max(1, w // factor), max(1, h // factor)))
    return pygame.transform.smoothscale(small, (w, h))


def glow(img, color, factor=6, pad=24):
    """Soft colored glow behind a text/shape surface."""
    w, h = img.get_size()
    base = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)
    tint = img.copy()
    tint.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
    base.blit(tint, (pad, pad))
    return blur(blur(base, factor), 2)


def vertical_gradient(size, top, bottom):
    w, h = size
    arr = np.zeros((h, w, 3), np.uint8)
    t = np.linspace(0, 1, h)[:, None]
    for i in range(3):
        arr[:, :, i] = (top[i] + (bottom[i] - top[i]) * t).astype(np.uint8)
    return pygame.surfarray.make_surface(arr.swapaxes(0, 1))


def alpha_surface(alpha, color):
    """Surface of a solid color with a per-pixel alpha array (h, w)."""
    h, w = alpha.shape
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((*color, 255))
    pygame.surfarray.pixels_alpha(s)[:] = alpha.T.astype(np.uint8)
    return s


def radial_blob(radius, color, max_alpha=90):
    y, x = np.mgrid[-radius:radius, -radius:radius]
    d = np.sqrt(x * x + y * y) / radius
    a = np.clip(1 - d, 0, 1) ** 2.2 * max_alpha
    return alpha_surface(a, color)


def edge_glow(size, color, thickness=140, max_alpha=170):
    w, h = size
    y, x = np.mgrid[0:h, 0:w]
    d = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y]).astype(np.float32)
    a = np.clip(1 - d / thickness, 0, 1) ** 2 * max_alpha
    return alpha_surface(a, color)


def vertical_fade(size, color, max_alpha, top_dark=True):
    w, h = size
    t = np.linspace(1, 0, h) if top_dark else np.linspace(0, 1, h)
    a = np.repeat((t ** 1.6 * max_alpha)[:, None], w, axis=1)
    return alpha_surface(a, color)


def ring(surf, center, radius, width, frac, color, track=(255, 255, 255, 40)):
    """Progress ring, frac 0..1 drawn clockwise from 12 o'clock."""
    size = radius * 2 + 6
    tmp = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    pygame.draw.circle(tmp, track, (c, c), radius, width)
    frac = max(0.0, min(1.0, frac))
    if frac > 0.002:
        steps = max(8, int(120 * frac))
        a0 = -math.pi / 2
        outer, inner = [], []
        for i in range(steps + 1):
            a = a0 + 2 * math.pi * frac * i / steps
            outer.append((c + math.cos(a) * radius, c + math.sin(a) * radius))
            inner.append((c + math.cos(a) * (radius - width), c + math.sin(a) * (radius - width)))
        poly = outer + inner[::-1]
        pygame.draw.polygon(tmp, color, poly)
        gfxdraw.aapolygon(tmp, [(int(x), int(y)) for x, y in poly], color)
        for a in (a0, a0 + 2 * math.pi * frac):   # round caps
            r = radius - width / 2
            pygame.draw.circle(tmp, color, (c + math.cos(a) * r, c + math.sin(a) * r), width / 2)
    surf.blit(tmp, (center[0] - c, center[1] - c))


def rounded_mask(size, radius):
    m = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(m, (255, 255, 255, 255), m.get_rect(), border_radius=radius)
    return m


def apply_mask(surf, mask):
    out = surf.convert_alpha()
    out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return out


def cv_to_surface(rgb):
    h, w = rgb.shape[:2]
    return pygame.image.frombuffer(np.ascontiguousarray(rgb).tobytes(), (w, h), "RGB")


def cover(frame_bgr, size, mirror=True):
    """Fill `size` with the camera frame (crop overflow). Returns surface, scale, offset."""
    W, H = size
    if mirror:
        frame_bgr = cv2.flip(frame_bgr, 1)
    h, w = frame_bgr.shape[:2]
    s = max(W / w, H / h)
    nw, nh = int(w * s + 0.5), int(h * s + 0.5)
    img = cv2.resize(frame_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    img = cv2.cvtColor(img[y0:y0 + H, x0:x0 + W], cv2.COLOR_BGR2RGB)
    return cv_to_surface(img), s, (x0, y0)


def fit_with_backdrop(rgb, size):
    """Fit a (portrait) frame inside `size`, filling the sides with a blurred, dark copy."""
    W, H = size
    h, w = rgb.shape[:2]
    s_cover = max(W / w, H / h)
    bg = cv2.resize(rgb, (int(w * s_cover) + 1, int(h * s_cover) + 1))
    bx, by = (bg.shape[1] - W) // 2, (bg.shape[0] - H) // 2
    bg = bg[by:by + H, bx:bx + W]
    bg = cv2.resize(cv2.resize(bg, (max(1, W // 12), max(1, H // 12))), (W, H))
    bg = (bg * 0.45).astype(np.uint8)
    s_fit = min(W / w, H / h)
    fw, fh = max(1, int(w * s_fit)), max(1, int(h * s_fit))
    fg = cv2.resize(rgb, (fw, fh), interpolation=cv2.INTER_AREA)
    x0, y0 = (W - fw) // 2, (H - fh) // 2
    bg[y0:y0 + fh, x0:x0 + fw] = fg
    return bg
