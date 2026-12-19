"""6-7: hands go up and down alternately like a scale. One hand up while the other
comes down. Every switch counts as one beat."""
from brainrot.moves.base import Move

SPLIT_IN = 0.18   # wrist height difference (in torso lengths) to count a side as "up"


class SixSeven(Move):
    key = "2"
    title = "6-7"
    tagline = "Alternate hands up and down"
    audio_file = "six_seven.mp3"
    guide_file = "six_seven.mp4"
    color = (40, 210, 255)
    instructions = [
        "Both hands out in front, palms up",
        "ONE hand goes up while the OTHER comes down",
        "switch back and forth: six... seven...",
    ]
    score_label = "BEATS"
    ranks = [(0, "NPC behaviour"), (8, "Kinda mid"), (16, "6-7 certified"), (26, "SIX SEVEN GOD")]
    active_hold = 1.2

    def reset(self):
        super().reset()
        self.last_up = None
        self.pop_next = "6"

    def update(self, body, now, dt, scoring=True):
        if body is None:
            self.hint = "Step into the frame"
            return
        if not (body.visible("left_wrist", 0.2) and body.visible("right_wrist", 0.2)):
            self.hint = "Show both hands"
            return

        lw, rw = body.p("left_wrist"), body.p("right_wrist")
        hip_y = body.hip_y
        if lw[1] > hip_y and rw[1] > hip_y:
            self.hint = "Raise your hands to chest height"
            return

        diff = (lw[1] - rw[1]) / body.torso  # >0: right hand is higher
        up = None
        if diff > SPLIT_IN and rw[1] < hip_y:
            up = "right"
        elif diff < -SPLIT_IN and lw[1] < hip_y:
            up = "left"

        if up and up != self.last_up:
            if self.last_up is not None:       # the first raise just arms the counter
                if scoring:
                    self.score += 1
                self.hit(now, self.pop_next)
                self.pop_next = "7" if self.pop_next == "6" else "6"
            self.last_up = up

        if self.is_active(now):
            self.hint = "SIX SEVEN!"
        else:
            other = "LEFT" if self.last_up == "right" else "RIGHT"
            self.hint = f"Now {other} hand up, other one down"
