"""MediaPipe Pose wrapper + a small Body helper with geometry shortcuts.

Landmarks keep their anatomical labels (the person's real left/right), but
x coordinates are mirrored so they line up with the selfie-style display.
"""
import cv2
import mediapipe as mp
import numpy as np

LM = {
    "nose": 0,
    "left_shoulder": 11, "right_shoulder": 12,
    "left_elbow": 13, "right_elbow": 14,
    "left_wrist": 15, "right_wrist": 16,
    "left_pinky": 17, "right_pinky": 18,
    "left_index": 19, "right_index": 20,
    "left_thumb": 21, "right_thumb": 22,
    "left_hip": 23, "right_hip": 24,
}

SKELETON = [
    ("left_shoulder", "right_shoulder"),
    ("left_shoulder", "left_elbow"), ("left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow"), ("right_elbow", "right_wrist"),
    ("left_shoulder", "left_hip"), ("right_shoulder", "right_hip"),
    ("left_hip", "right_hip"),
    ("left_wrist", "left_index"), ("right_wrist", "right_index"),
]


class Body:
    def __init__(self, pts: np.ndarray, vis: np.ndarray):
        self.pts = pts  # (33, 2) pixel coords in display (mirrored) space
        self.vis = vis  # (33,) visibility 0..1

    def p(self, name):
        return self.pts[LM[name]]

    def visible(self, name, thr=0.35):
        return self.vis[LM[name]] >= thr

    def dist(self, a, b):
        return float(np.linalg.norm(self.p(a) - self.p(b)))

    @property
    def shoulder_mid(self):
        return (self.p("left_shoulder") + self.p("right_shoulder")) / 2

    @property
    def shoulder_width(self):
        return max(self.dist("left_shoulder", "right_shoulder"), 1.0)

    @property
    def hips_visible(self):
        return self.visible("left_hip", 0.4) and self.visible("right_hip", 0.4)

    @property
    def torso(self):
        """Shoulder-to-hip length (estimated when hips are out of frame)."""
        if self.hips_visible:
            hip_mid = (self.p("left_hip") + self.p("right_hip")) / 2
            return max(float(np.linalg.norm(hip_mid - self.shoulder_mid)), 1.0)
        return 1.4 * self.shoulder_width

    @property
    def hip_y(self):
        return self.shoulder_mid[1] + self.torso

    def across(self, pt):
        """Position of pt along the right->left shoulder axis: right shoulder = -1, left = +1."""
        rs, ls = self.p("right_shoulder"), self.p("left_shoulder")
        axis = ls - rs
        n = np.linalg.norm(axis)
        if n < 1:
            return 0.0
        return float(np.dot(pt - self.shoulder_mid, axis / n) / (n / 2))


class PoseTracker:
    def __init__(self):
        self.pose = mp.solutions.pose.Pose(
            model_complexity=1,
            smooth_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

    def process(self, frame_bgr):
        """frame_bgr is the raw (un-mirrored) camera frame."""
        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        res = self.pose.process(rgb)
        if not res.pose_landmarks:
            return None
        lms = res.pose_landmarks.landmark
        pts = np.array([[(1.0 - l.x) * w, l.y * h] for l in lms], dtype=np.float32)
        vis = np.array([l.visibility for l in lms], dtype=np.float32)
        return Body(pts, vis)

    def close(self):
        self.pose.close()
