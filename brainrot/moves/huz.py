"""HUZ HUZ HUZ: forearms cross into an X on the chest (one arm or both),
then open wide, then cross again. Every cross counts as one HUZ.

Tuned on the sample video: while crossed, MediaPipe places the wrists near the
middle of the chest (they rarely pass the midline), so a wrist only has to come
in toward the centre at chest height, not all the way to the opposite shoulder.
"""
from brainrot.moves.base import Move

# wrist position across the body: own shoulder = -1, midline = 0, other shoulder = +1
IN_ACROSS = -0.65    # wrist closer to the centre than this = arm is "in" (crossing)
OUT_ACROSS = -1.0    # wrist back out past its own shoulder = arm is open again
# wrist height relative to shoulders, in torso lengths (negative = above shoulders)
BAND_TOP, BAND_BOTTOM = -0.75, 0.50   # chest band for a cross
OUT_BELOW = 0.65                      # dropping the hand this low also re-opens the arm
DEBOUNCE = 0.22                       # both arms crossing together = one HUZ


class HuzHuzHuz(Move):
    key = "1"
    title = "HUZ HUZ HUZ"
    tagline = "Cross your arms into an X"
    audio_file = "huz_huz_huz.mp3"
    guide_file = "huz_huz_huz.mp4"
    guide_start = 0.2
    color = (255, 140, 40)
    instructions = [
        "Cross your forearms into an X on your chest",
        "Open them wide, then cross again",
        "One arm at a time works too",
    ]
    score_label = "HUZ"
    ranks = [(0, "NPC behaviour"), (6, "HUZ apprentice"), (12, "Certified HUZZER"), (20, "HUZ HUZ GOD")]
    active_hold = 2.0

    def reset(self):
        super().reset()
        self.arm_in = {"right": False, "left": False}

    def update(self, body, now, dt, scoring=True):
        if body is None:
            self.hint = "Step into the frame"
            return

        top = body.shoulder_mid[1] + BAND_TOP * body.torso
        bottom = body.shoulder_mid[1] + BAND_BOTTOM * body.torso
        out_y = body.shoulder_mid[1] + OUT_BELOW * body.torso

        for side, sign in (("right", 1), ("left", -1)):
            wname = f"{side}_wrist"
            if not body.visible(wname, 0.25):
                continue
            w = body.p(wname)
            pos = body.across(w) * sign   # -1 at own shoulder, rises toward the other side
            if not self.arm_in[side]:
                if pos > IN_ACROSS and top <= w[1] <= bottom:
                    self.arm_in[side] = True
                    if now - self.last_hit > DEBOUNCE:
                        if scoring:
                            self.score += 1
                        self.hit(now, "HUZ!")
                    else:
                        self.last_hit = now
            elif pos < OUT_ACROSS or w[1] > out_y:
                self.arm_in[side] = False

        if self.is_active(now):
            self.hint = "HUZ HUZ HUZ!"
        elif any(self.arm_in.values()):
            self.hint = "Now open your arms wide"
        else:
            self.hint = "Cross your arms into an X"

