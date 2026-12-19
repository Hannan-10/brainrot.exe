"""GO SCUBA: left hand pinches the nose while the right hand wafts the air toward
your face (smelling / farming that aura). Score = seconds of aura farmed."""
from collections import deque

import numpy as np

from brainrot import config
from brainrot.moves.base import Move

NOSE_DIST = 0.55      # hand-to-nose distance (in shoulder widths) that counts as "on nose"
WAFT_WINDOW = 0.8     # seconds of motion history for the aura hand
WAFT_PATH = 0.45      # path length (shoulder widths) within the window that counts as wafting


class Scuba(Move):
    key = "3"
    title = "GO SCUBA"
    tagline = "Hold your nose, farm the aura"
    audio_file = "scuba.mp3"
    guide_file = "scuba.mp4"
    guide_start = 0.25
    color = (255, 80, 170)
    instructions = [
        "LEFT hand pinches your nose",
        "RIGHT hand up, waft the aura toward your face",
        "keep it going to farm aura points",
    ]
    score_label = "AURA"
    ranks = [(0, "Zero aura"), (300, "Aura detected"), (700, "Aura farmer"), (1100, "AURA LORD")]
    active_hold = 0.4

    def reset(self):
        super().reset()
        self.aura_time = 0.0
        self.trail = deque()
        self.trail_side = None

    def _nose_dist(self, body, side):
        nose = body.p("nose")
        best = 1e9
        for part in ("wrist", "index", "thumb"):
            name = f"{side}_{part}"
            if body.visible(name, 0.3):
                best = min(best, float(np.linalg.norm(body.p(name) - nose)))
        return best / body.shoulder_width

    def update(self, body, now, dt, scoring=True):
        if body is None or not body.visible("nose", 0.5):
            self.hint = "Step into the frame, face the camera"
            return

        if config.SCUBA_STRICT_LEFT_HAND:
            nose_side = "left"
        else:
            nose_side = min(("left", "right"), key=lambda s: self._nose_dist(body, s))
        aura_side = "right" if nose_side == "left" else "left"

        on_nose = self._nose_dist(body, nose_side) < NOSE_DIST

        # track the aura hand's motion
        wname = f"{aura_side}_wrist"
        if aura_side != self.trail_side:
            self.trail.clear()
            self.trail_side = aura_side
        raised = False
        if body.visible(wname, 0.3):
            w = body.p(wname)
            raised = w[1] < body.hip_y - 0.15 * body.torso
            self.trail.append((now, w.copy()))
        while self.trail and now - self.trail[0][0] > WAFT_WINDOW:
            self.trail.popleft()
        path = sum(
            float(np.linalg.norm(b[1] - a[1])) for a, b in zip(self.trail, list(self.trail)[1:])
        ) / body.shoulder_width
        wafting = raised and path > WAFT_PATH

        if on_nose and wafting:
            first = not self.is_active(now)
            self.hit(now, "SCUBA!" if first else "")
            if scoring:
                self.aura_time += dt
                self.score = int(self.aura_time * 100)
            self.hint = "AURA FARMING!"
        elif not on_nose:
            self.hint = f"Pinch your nose with your {nose_side.upper()} hand"
        elif not raised:
            self.hint = f"Raise your {aura_side.upper()} hand"
        else:
            self.hint = f"Waft the aura with your {aura_side.upper()} hand"
