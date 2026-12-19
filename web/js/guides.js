// Animated stick-figure guides for each move (mirror view: your LEFT hand is on screen-left).

const BOX_W = 190, BOX_H = 250, CX = 95;
const UPPER = 36, FORE = 34;

const lerp = (a, b, t) => a + (b - a) * t;
const lerpP = (p, q, t) => [lerp(p[0], q[0], t), lerp(p[1], q[1], t)];
const ease = (t) => t * t * (3 - 2 * t);
const ramp = (x, a, b) => Math.min(1, Math.max(0, (x - a) / (b - a)));

/** Two-bone IK: returns [elbow, wrist] with the elbow bent outward/down. */
function arm(shoulder, target, side) {
  const dx = target[0] - shoulder[0], dy = target[1] - shoulder[1];
  const d = Math.min(Math.hypot(dx, dy), UPPER + FORE - 0.5);
  const base = Math.atan2(dy, dx);
  const cosA = (UPPER * UPPER + d * d - FORE * FORE) / (2 * UPPER * d || 1);
  const a = Math.acos(Math.max(-1, Math.min(1, cosA)));
  const cand = [base + a, base - a].map((ang) => [shoulder[0] + Math.cos(ang) * UPPER, shoulder[1] + Math.sin(ang) * UPPER]);
  // pick the elbow solution closest to a natural "out and down" spot
  const hint = [shoulder[0] + side * 30, shoulder[1] + 34];
  const d2 = (e) => (e[0] - hint[0]) ** 2 + (e[1] - hint[1]) ** 2;
  const elbow = d2(cand[0]) <= d2(cand[1]) ? cand[0] : cand[1];
  const wrist = [shoulder[0] + Math.cos(base) * d, shoulder[1] + Math.sin(base) * d];
  return [elbow, wrist];
}

function pose(id, t) {
  let bob = 0, L, R, head = [CX, 38], extras = [];
  if (id === "huz") {
    const P = 1.3, p = (t % P) / P;
    const cR = ease(ramp(p, 0.08, 0.28)) * (1 - ease(ramp(p, 0.72, 0.9)));
    const cL = ease(ramp(p, 0.24, 0.44)) * (1 - ease(ramp(p, 0.72, 0.9)));
    L = lerpP([46, 38], [114, 100], cL);
    R = lerpP([144, 38], [76, 104], cR);
    bob = -3 * Math.abs(Math.sin(p * Math.PI * 2));
    for (const at of [0.28, 0.44]) {
      const age = p - at;
      if (age >= 0 && age < 0.22) extras.push({ text: "HUZ!", a: 1 - age / 0.22, at: [152, 30 - age * 50] });
    }
  } else if (id === "67") {
    const P = 0.9, s = Math.sin((t / P) * Math.PI * 2);
    L = [60, 108 - 24 * s];
    R = [130, 108 + 24 * s];
    bob = -2 * Math.abs(s);
    extras.push({ text: s > 0 ? "6" : "7", a: Math.abs(s), at: s > 0 ? [L[0] - 4, L[1] - 26] : [R[0] + 4, R[1] - 26] });
  } else {
    const P = 0.7, q = (t / P) * Math.PI * 2;
    head = [CX + Math.sin(t * 3) * 1.5, 38 + Math.sin(t * 6) * 1.2];
    L = [88, 58];
    R = [134 + 14 * Math.sin(q), 64 + 11 * Math.cos(q)];
    extras.push({ pinch: true });
    for (let k = 0; k < 6; k++) {
      const u = (t * 0.9 + k / 6) % 1;
      const from = [R[0] + 6, R[1] - 4], to = [head[0] + 4, head[1] + 4];
      const pt = lerpP(from, to, u);
      pt[1] -= Math.sin(u * Math.PI) * 14;
      extras.push({ spark: pt, a: Math.sin(u * Math.PI), r: 2 + (k % 3) });
    }
  }
  return { bob, L, R, head, extras };
}

export function drawGuide(ctx, id, t, w, h, color) {
  ctx.clearRect(0, 0, w, h);
  const s = (h / BOX_H) * 0.94;
  ctx.save();
  ctx.translate((w - BOX_W * s) / 2, h * 0.03);
  ctx.scale(s, s);

  const { bob, L, R, head, extras } = pose(id, t);
  ctx.translate(0, bob);

  const neck = [CX, 58], pelvis = [CX, 138];
  const Ls = [72, 68], Rs = [118, 68];
  const Lh = [82, 138], Rh = [108, 138];
  const [Le, Lw] = arm(Ls, L, -1);
  const [Re, Rw] = arm(Rs, R, 1);

  // floor shadow
  ctx.fillStyle = "rgba(0,0,0,.35)";
  ctx.beginPath(); ctx.ellipse(CX, 236 - bob, 46, 7, 0, 0, Math.PI * 2); ctx.fill();

  ctx.lineCap = "round"; ctx.lineJoin = "round";
  ctx.shadowColor = color; ctx.shadowBlur = 16;
  ctx.strokeStyle = color;

  const line = (pts, wdt) => {
    ctx.lineWidth = wdt; ctx.beginPath(); ctx.moveTo(...pts[0]);
    for (const q of pts.slice(1)) ctx.lineTo(...q);
    ctx.stroke();
  };
  // legs + torso (slightly dimmer)
  ctx.globalAlpha = 0.75;
  line([Lh, [78, 186], [74, 230]], 9);
  line([Rh, [112, 186], [116, 230]], 9);
  line([Ls, Lh, Rh, Rs, Ls], 8);
  line([neck, pelvis], 6);
  ctx.globalAlpha = 1;

  // head
  ctx.lineWidth = 7;
  ctx.beginPath(); ctx.arc(head[0], head[1], 17, 0, Math.PI * 2); ctx.stroke();
  ctx.shadowBlur = 0;
  ctx.fillStyle = "rgba(255,255,255,.9)";
  ctx.beginPath(); ctx.arc(head[0] - 6, head[1] - 2, 2.2, 0, 7); ctx.arc(head[0] + 6, head[1] - 2, 2.2, 0, 7); ctx.fill();
  ctx.shadowBlur = 16;

  // arms (drawn last so crossings read clearly)
  line([Rs, Re, Rw], 10);
  line([Ls, Le, Lw], 10);

  ctx.shadowBlur = 10; ctx.shadowColor = "#fff"; ctx.fillStyle = "#fff";
  for (const q of [Lw, Rw]) { ctx.beginPath(); ctx.arc(q[0], q[1], 6, 0, Math.PI * 2); ctx.fill(); }

  for (const e of extras) {
    if (e.pinch) {   // finger to the nose
      ctx.strokeStyle = "#fff"; ctx.lineWidth = 4;
      ctx.beginPath(); ctx.moveTo(...Lw); ctx.lineTo(head[0] - 1, head[1] + 5); ctx.stroke();
    } else if (e.spark) {
      ctx.globalAlpha = e.a; ctx.fillStyle = color; ctx.shadowColor = color;
      ctx.beginPath(); ctx.arc(e.spark[0], e.spark[1], e.r, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 1;
    } else if (e.text) {
      ctx.globalAlpha = e.a; ctx.fillStyle = "#fff"; ctx.shadowColor = color; ctx.shadowBlur = 14;
      ctx.font = "900 24px Outfit, Segoe UI, sans-serif"; ctx.textAlign = "center";
      ctx.fillText(e.text, e.at[0], e.at[1]);
      ctx.globalAlpha = 1;
    }
  }
  ctx.restore();
}
