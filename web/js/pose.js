// MediaPipe Pose (browser) + Body geometry helpers.
// Landmarks keep their anatomical labels (the person's real left/right) while
// x is mirrored so points line up with the selfie-style (mirrored) video.
import { FilesetResolver, PoseLandmarker } from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21/vision_bundle.mjs";

const WASM = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21/wasm";
// Self-hosted copy of Google's pose_landmarker_full (float16) model.
const MODEL = new URL("../assets/models/pose_landmarker_full.task", import.meta.url).href;
const MODEL_BYTES = 9398198;   // uncompressed size, for the progress bar

export const LM = {
  nose: 0,
  left_shoulder: 11, right_shoulder: 12,
  left_elbow: 13, right_elbow: 14,
  left_wrist: 15, right_wrist: 16,
  left_index: 19, right_index: 20,
  left_thumb: 21, right_thumb: 22,
  left_hip: 23, right_hip: 24,
};

export const SKELETON = [
  ["left_shoulder", "right_shoulder"],
  ["left_shoulder", "left_elbow"], ["left_elbow", "left_wrist"],
  ["right_shoulder", "right_elbow"], ["right_elbow", "right_wrist"],
  ["left_shoulder", "left_hip"], ["right_shoulder", "right_hip"],
  ["left_hip", "right_hip"],
  ["left_wrist", "left_index"], ["right_wrist", "right_index"],
];

const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

export class Body {
  constructor(pts, vis) {
    this.pts = pts;   // [[x, y], ...] in mirrored video-pixel space
    this.vis = vis;   // visibility 0..1
  }
  p(name) { return this.pts[LM[name]]; }
  visible(name, thr = 0.35) { return this.vis[LM[name]] >= thr; }
  get shoulderMid() {
    const a = this.p("left_shoulder"), b = this.p("right_shoulder");
    return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  }
  get shoulderWidth() { return Math.max(dist(this.p("left_shoulder"), this.p("right_shoulder")), 1); }
  get hipsVisible() { return this.visible("left_hip", 0.4) && this.visible("right_hip", 0.4); }
  get torso() {
    if (this.hipsVisible) {
      const a = this.p("left_hip"), b = this.p("right_hip");
      return Math.max(dist([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], this.shoulderMid), 1);
    }
    return 1.4 * this.shoulderWidth;
  }
  get hipY() { return this.shoulderMid[1] + this.torso; }
  /** Position along the right->left shoulder axis: right shoulder = -1, left = +1. */
  across(pt) {
    const rs = this.p("right_shoulder"), ls = this.p("left_shoulder");
    const ax = [ls[0] - rs[0], ls[1] - rs[1]];
    const n = Math.hypot(ax[0], ax[1]);
    if (n < 1) return 0;
    const m = this.shoulderMid;
    return ((pt[0] - m[0]) * ax[0] + (pt[1] - m[1]) * ax[1]) / n / (n / 2);
  }
}

/** Download the model with progress callbacks (0..1). */
async function fetchModel(onProgress) {
  const res = await fetch(MODEL);
  if (!res.ok) throw new Error(`Model download failed (${res.status})`);
  if (!res.body) return new Uint8Array(await res.arrayBuffer());
  // Hosts like GitHub Pages gzip the file: content-length is then the compressed size,
  // while the stream yields uncompressed bytes. Use the real size for progress in that case.
  const compressed = !!res.headers.get("content-encoding");
  const total = (!compressed && Number(res.headers.get("content-length"))) || MODEL_BYTES;
  const reader = res.body.getReader();
  const chunks = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    got += value.length;
    onProgress?.(Math.min(got / total, 0.99));
  }
  const buf = new Uint8Array(got);
  let off = 0;
  for (const c of chunks) { buf.set(c, off); off += c.length; }
  onProgress?.(1);
  return buf;
}

export class PoseTracker {
  static async create(onProgress) {
    const [vision, model] = await Promise.all([FilesetResolver.forVisionTasks(WASM), fetchModel(onProgress)]);
    const opts = (delegate) => ({
      baseOptions: { modelAssetBuffer: model, delegate },
      runningMode: "VIDEO",
      numPoses: 1,
      minPoseDetectionConfidence: 0.5,
      minPosePresenceConfidence: 0.5,
      minTrackingConfidence: 0.5,
    });
    // GPU is fastest, but on some machines it fails or hangs: fall back to CPU after a timeout.
    let lm;
    try {
      lm = await Promise.race([
        PoseLandmarker.createFromOptions(vision, { ...opts("GPU"), baseOptions: { modelAssetBuffer: model.slice(), delegate: "GPU" } }),
        new Promise((_, rej) => setTimeout(() => rej(new Error("GPU init timed out")), 6000)),
      ]);
    } catch (e) {
      console.warn("GPU delegate unavailable, using CPU:", e.message || e);
      const fresh = await FilesetResolver.forVisionTasks(WASM);   // a hung GPU init can block the old instance
      lm = await PoseLandmarker.createFromOptions(fresh, opts("CPU"));
    }
    const t = new PoseTracker();
    t.lm = lm;
    t.lastTs = 0;
    return t;
  }

  /** Returns a Body or null. */
  process(video) {
    const w = video.videoWidth, h = video.videoHeight;
    if (!w || !h) return null;
    let ts = performance.now();
    if (ts <= this.lastTs) ts = this.lastTs + 1;   // timestamps must increase
    this.lastTs = ts;
    const res = this.lm.detectForVideo(video, ts);
    const lms = res.landmarks && res.landmarks[0];
    if (!lms) return null;
    const pts = lms.map((l) => [(1 - l.x) * w, l.y * h]);
    let vis = lms.map((l) => l.visibility ?? 0);
    // Some builds report visibility as 0 for everything: fall back to "inside the frame".
    if (Math.max(...vis) < 0.01) {
      vis = lms.map((l) => (l.x > -0.05 && l.x < 1.05 && l.y > -0.05 && l.y < 1.05 ? 0.9 : 0));
    }
    return new Body(pts, vis);
  }
}
