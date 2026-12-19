"""Base class for a detectable meme move."""
from brainrot import config


class Move:
    key = ""            # menu hotkey
    title = ""
    tagline = ""
    audio_file = ""
    guide_file = ""
    guide_start = 0.0         # seconds to skip at the start of the guide clip
    color = (255, 255, 255)   # RGB accent
    instructions: list = []
    score_label = "POINTS"
    ranks = [(0, "")]         # (min score, title) ascending
    active_hold = 1.0         # seconds the audio keeps playing after the last detection

    def __init__(self):
        self.reset()

    @property
    def audio_path(self):
        return config.AUDIO_DIR / self.audio_file

    @property
    def guide_path(self):
        return config.GUIDE_DIR / self.guide_file

    def reset(self):
        self.score = 0
        self.hint = "Step into the frame"
        self.last_hit = -1e9      # last time the move was detected
        self.pop_text = ""        # short flash text on each rep
        self.pop_time = -1e9

    def hit(self, now, pop=""):
        self.last_hit = now
        if pop:
            self.pop_text, self.pop_time = pop, now

    def is_active(self, now):
        return now - self.last_hit <= self.active_hold

    def update(self, body, now, dt, scoring=True):
        """body is a pose_tracker.Body or None. Override in subclasses."""
        raise NotImplementedError

    def score_text(self):
        return str(self.score)

    def rank(self):
        title = self.ranks[0][1]
        for threshold, name in self.ranks:
            if self.score >= threshold:
                title = name
        return title
