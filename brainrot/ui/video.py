"""Looping guide clips (silent) shown on the menu cards and during play."""
import time

import cv2

from brainrot import config
from brainrot.ui import draw


class VideoLoop:
    def __init__(self, path, start=0.0, crop=config.GUIDE_CROP):
        self.cap = cv2.VideoCapture(str(path)) if path.exists() else None
        self.ok = bool(self.cap and self.cap.isOpened())
        self.crop = crop
        self.fps = (self.cap.get(cv2.CAP_PROP_FPS) or 30) if self.ok else 30
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)) if self.ok else 0
        self.first = min(int(start * self.fps), max(self.n - 1, 0))
        self.n -= self.first
        self.t0 = time.time()
        self.idx = -1
        self.rgb = None
        self._cache = {}

    def _frame(self, now):
        if not self.ok or self.n <= 0:
            return None
        target = int((now - self.t0) * self.fps) % self.n
        if target == self.idx and self.rgb is not None:
            return self.rgb
        if target < self.idx or self.idx < 0:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.first)
            self.idx = -1
        while self.idx < target - 1:
            if not self.cap.grab():
                break
            self.idx += 1
        ok, f = self.cap.read()
        self.idx += 1
        if not ok:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.first)
            self.idx = -1
            return self.rgb
        h, w = f.shape[:2]
        x0, y0, x1, y1 = self.crop
        f = f[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
        self.rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
        self._cache.clear()
        return self.rgb

    def surface(self, now, size, radius=18):
        """Current frame fitted into `size` with rounded corners (None if unavailable)."""
        rgb = self._frame(now)
        if rgb is None:
            return None
        key = (size, radius)
        if key not in self._cache:
            img = draw.cv_to_surface(draw.fit_with_backdrop(rgb, size))
            self._cache[key] = draw.apply_mask(img, draw.rounded_mask(size, radius))
        return self._cache[key]

    def close(self):
        if self.cap:
            self.cap.release()
